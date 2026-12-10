"""The scheduler tick.

Short lived by design: lock, reconcile, schedule, admit, heartbeat, exit. The
next tick recovers whatever this one left behind, so a crash costs a cycle and
never strands the queue.
"""
from __future__ import annotations

import json
import os
import re
import uuid

from . import VERSION
from . import brief
from . import config
from . import executor
from . import observers
from . import policy as policymod
from .lifecycle import retry_or_block
from .store import now, utc_day
from .systemd import unit_name


def mode_of(policy):
    if os.path.exists(config.pause_flag()):
        return "paused"
    if policy.get("mode") == "pause":
        return "paused"
    return "run"


def _log(entry):
    os.makedirs(config.logs_dir(), exist_ok=True)
    with open(os.path.join(config.logs_dir(), "tick.jsonl"), "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry, sort_keys=True) + "\n")


def _write_brief(store, policy):
    try:
        brief.write_brief(store, policy)
    except Exception as exc:
        store.event("brief.error", "runtime", {"error": str(exc)})


def sync_objectives(store, policy):
    for obj in policy["objectives"]:
        store.upsert_objective(obj["name"], obj)
    store.prune_objectives(obj["name"] for obj in policy["objectives"])


def reject(store, job, reason):
    store.transition(
        job["id"],
        ["queued"],
        "rejected",
        ended_at=now(),
        error_class=reason,
        verdict="rejected",
        summary=reason,
    )


def reconcile(store, policy, system, ts):
    grace = policy["caps"]["reconcile_grace_seconds"]
    stale = policy["caps"]["stale_after_seconds"]
    threshold = max(grace, stale)
    abandoned = []
    for job in store.list_jobs(states=["running", "verifying"], limit=200):
        unit = job.get("unit") or unit_name(job["id"])
        active = system.is_active(unit)
        if active is None or active:
            continue
        last = job.get("heartbeat_at") or job.get("started_at") or job["created_at"]
        if ts - int(last) < threshold:
            continue
        store.transition(
            job["id"],
            [job["state"]],
            "failed",
            ended_at=ts,
            error_class="abandoned",
            verdict="failed",
            summary="unit is not active and the job never wrote a verdict",
        )
        retry_or_block(store, store.get_job(job["id"]))
        abandoned.append(job["id"])
    return abandoned


def schedule_due(store, policy, ts):
    scheduled = []
    for obj in policy["objectives"]:
        if obj["status"] != "active":
            continue
        for entry in obj["schedule"]:
            kind = entry["kind"]
            if store.has_open(obj["name"], kind):
                continue
            last = store.last_job_at(obj["name"], kind)
            if last is not None and ts - int(last) < entry["every_minutes"] * 60:
                continue
            previous = store.last_job(obj["name"], kind)
            if previous is not None and previous["state"] == "rejected" and last is not None and ts - int(last) < 21600:
                continue
            repo = entry.get("repo")
            if repo is None and obj["repos"]:
                repo = obj["repos"][0]
            job_id = store.enqueue(
                obj["name"],
                kind,
                repo=repo,
                level=0,
                fingerprint="schedule:%s:%s" % (obj["name"], kind),
            )
            scheduled.append(job_id)
    return scheduled


def _swap_mib():
    path = os.environ.get("MIDE_RUNTIME_GUARD_STATUS", "/var/lib/agent-guard/last-status")
    try:
        with open(path, "r", encoding="utf-8") as handle:
            text = handle.read()
    except OSError:
        return None
    match = re.search(r"agent_swap=(\d+)MiB", text)
    return int(match.group(1)) if match else None


def backpressure(limit_mib=2048):
    """No new job while the agent slice is swapping hard."""
    swap = _swap_mib()
    return swap is not None and swap >= limit_mib


def admit(store, policy, system, ts):
    if backpressure():
        return []
    caps = policy["caps"]
    slots = caps["max_concurrent"] - store.active_count()
    if slots <= 0:
        return []
    day = utc_day(ts)
    total = store.ledger_total(day)
    launched = []
    queued = store.list_jobs(states=["queued"], limit=200, order="asc")
    for job in queued:
        if slots <= 0 or total["jobs"] >= caps["max_jobs_per_day"] or total["tokens"] >= caps["max_tokens_per_day"]:
            break
        obj = policymod.objective(policy, job["objective"])
        if obj is None:
            reject(store, job, "no_objective")
            continue
        if obj["status"] != "active":
            continue
        if not policymod.level_allowed(obj, job["level"], policymod.RUNTIME_MAX_LEVEL):
            reject(store, job, "level_not_granted")
            continue
        ledger = store.ledger(day, job["objective"])
        if caps["max_jobs_per_objective_per_day"] and ledger["jobs"] >= caps["max_jobs_per_objective_per_day"]:
            continue
        if obj["jobs_per_day"] and ledger["jobs"] >= obj["jobs_per_day"]:
            continue
        if obj["tokens_per_day"] and ledger["tokens"] >= obj["tokens_per_day"]:
            continue
        if mode_of(policy) != "run":
            break
        try:
            ok = executor.launch(store, policy, system, job)
        except Exception as exc:
            current = store.get_job(job["id"])
            if current and current["state"] == "queued":
                store.transition(
                    job["id"],
                    ["queued"],
                    "failed",
                    ended_at=ts,
                    error_class="launch_failed",
                    verdict="failed",
                    summary=str(exc),
                )
                retry_or_block(store, store.get_job(job["id"]))
            continue
        if ok:
            store.add_ledger(day, job["objective"], jobs=1)
            total["jobs"] += 1
            slots -= 1
            launched.append(job["id"])
    return launched


def cleanup_workspaces(store):
    """Remove worktrees for jobs that can no longer use them.

    Covers launch failures and blocks, where `job_run` never got to clean up.
    Artifacts stay; only the checkout goes.
    """
    for job in store.list_jobs(states=["succeeded", "failed", "blocked", "rejected"], limit=1000):
        if job.get("worktree"):
            executor.remove_workspace(job)
            store.set_fields(job["id"], worktree=None)


def run_tick(store, policy, system, ts=None):
    ts = ts or now()
    mode = mode_of(policy)
    result = {"mode": mode, "launched": [], "abandoned": [], "scheduled": [], "skipped": None, "observed": {}}
    if mode != "run":
        store.heartbeat(mode, VERSION)
        _write_brief(store, policy)
        _log({"ts": ts, **result})
        return result

    holder = "%s-%s" % (os.getpid(), uuid.uuid4().hex[:8])
    ttl = 120
    if not store.acquire_lock("tick", holder, ttl):
        result["skipped"] = "locked"
        _log({"ts": ts, **result})
        return result
    store.heartbeat(mode, VERSION)
    final_mode = mode_of(policy)
    if final_mode != "run":
        store.heartbeat("paused", VERSION)
        result["mode"] = "paused"
        store.release_lock("tick", holder)
        _write_brief(store, policy)
        _log({"ts": ts, **result})
        return result
    store.heartbeat("run", VERSION)
    try:
        sync_objectives(store, policy)
        try:
            result["observed"] = observers.observe(store, policy, ts)
            active = [obj for obj in policy["objectives"] if obj["status"] == "active"]
            repos = {repo for obj in active for repo in observers.repos_for(obj)}
            result["resolved_orphans"] = store.resolve_inactive(repos)
        except Exception as exc:
            store.event("observer.error", "tick", {"error": str(exc)})
            result["observed"] = {"errors": [{"source": "tick", "error": str(exc)}]}
        result["abandoned"] = reconcile(store, policy, system, ts)
        result["scheduled"] = schedule_due(store, policy, ts)
        if not store.acquire_lock("tick", holder, ttl):
            result["skipped"] = "lock_lost"
            _log({"ts": ts, **result})
            return result
        result["launched"] = admit(store, policy, system, ts)
        cleanup_workspaces(store)
        _write_brief(store, policy)
    finally:
        store.release_lock("tick", holder)
    _log({"ts": ts, **result})
    return result
