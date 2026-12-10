"""Execution: one worktree, one transient unit, one verdict.

The unit runs `mide_runtime.py job-run --job N`, which writes the verdict to
the store. systemd supervises the process; the store is the source of truth, so
a killed unit is detected by the next tick rather than by exit-code plumbing.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import traceback

from . import config
from . import jobs as jobkinds
from .lifecycle import retry_or_block
from .store import now
from .systemd import is_valid_unit, unit_name


def _slug(path):
    return os.path.basename(path.rstrip("/")) or "repo"


def _git(repo, args):
    try:
        return subprocess.run(
            ["git", "-C", repo] + args,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=60,
        )
    except subprocess.TimeoutExpired as exc:
        return subprocess.CompletedProcess(["git"] + args, 124, "", "timeout: %s" % exc)


def _workspace_root():
    return os.path.realpath(config.workspaces_dir())


def _inside_workspaces(path):
    root = _workspace_root()
    real = os.path.realpath(path)
    return real.startswith(root + os.sep)


def create_workspace(job):
    repo = job.get("repo")
    if not repo:
        return None
    root = _workspace_root()
    os.makedirs(root, exist_ok=True)
    path = os.path.join(root, "mide-%s-%s" % (job["id"], _slug(repo)))
    if not _inside_workspaces(path):
        raise RuntimeError("workspace path escapes the workspace root: %s" % path)
    if os.path.exists(path):
        _git(repo, ["worktree", "remove", "--force", "--", path])
    proc = _git(repo, ["worktree", "add", "--detach", "--", path, "HEAD"])
    if proc.returncode != 0:
        raise RuntimeError("git worktree add failed: %s" % (proc.stderr.strip() or proc.stdout.strip()))
    return path


def remove_workspace(job):
    repo = job.get("repo")
    path = job.get("worktree")
    if not (repo and path and _inside_workspaces(path)):
        return
    if not os.path.exists(path):
        return
    _git(repo, ["worktree", "remove", "--force", "--", path])
    _git(repo, ["worktree", "prune"])


def unit_properties(caps):
    return {
        "MemoryMax": str(caps["memory_max_bytes"]),
        "MemorySwapMax": str(caps["memory_swap_max_bytes"]),
        "CPUQuota": "%d%%" % caps["cpu_quota_percent"],
        "TasksMax": str(caps["tasks_max"]),
        "RuntimeMaxSec": "%ds" % caps["max_runtime_seconds"],
    }


def _env():
    env = {
        "MIDE_HOME": config.mide_home(),
        "MIDE_DATA": config.data_home(),
        "MIDE_RUNTIME_HOME": config.runtime_home(),
    }
    for key in (
        "MIDE_RUNTIME_KEEP_WORKTREE",
        "MIDE_RUNTIME_FAKE_SLEEP",
        "MIDE_RUNTIME_FAKE_EXIT",
        "MIDE_RUNTIME_GUARD_STATUS",
        "MIDE_RUNTIME_POLICY",
    ):
        if key in os.environ:
            env[key] = os.environ[key]
    return env


def launch(store, policy, system, job):
    job_id = job["id"]
    unit = unit_name(job_id)
    worktree = job.get("worktree")
    if job.get("repo") and (not worktree or not os.path.isdir(worktree) or not _inside_workspaces(worktree)):
        worktree = create_workspace(job)
        store.set_fields(job_id, worktree=worktree)
        job = store.get_job(job_id)

    if os.path.exists(config.pause_flag()):
        return False
    store.transition(job_id, ["queued"], "running", unit=unit, started_at=now(), heartbeat_at=now())
    argv = [sys.executable, config.entry_script(), "job-run", "--job", str(job_id)]
    try:
        system.run_unit(
            unit,
            argv,
            worktree or config.runtime_home(),
            _env(),
            unit_properties(policy["caps"]),
        )
    except Exception as exc:
        store.transition(
            job_id,
            ["running"],
            "failed",
            ended_at=now(),
            error_class="launch_failed",
            verdict="failed",
            summary=str(exc),
        )
        retry_or_block(store, store.get_job(job_id))
        return False
    return True


def job_run(store, policy, job_id):
    job = store.get_job(job_id)
    if job is None or job["state"] != "running":
        return 2

    artifact_dir = os.path.join(config.artifacts_dir(), str(job_id))
    if os.path.islink(artifact_dir) or (os.path.exists(artifact_dir) and not os.path.isdir(artifact_dir)):
        store.transition(
            job_id,
            ["running"],
            "failed",
            ended_at=now(),
            error_class="bad_artifact_dir",
            verdict="failed",
            summary="artifact directory is not a real directory",
        )
        retry_or_block(store, store.get_job(job_id))
        return 1
    shutil.rmtree(artifact_dir, ignore_errors=True)
    os.makedirs(artifact_dir, exist_ok=True)
    workdir = job.get("worktree")
    if workdir and not _inside_workspaces(workdir):
        store.transition(
            job_id,
            ["running"],
            "failed",
            ended_at=now(),
            error_class="bad_worktree",
            verdict="failed",
            summary="worktree is outside the workspace root",
        )
        retry_or_block(store, store.get_job(job_id))
        return 1
    workdir = os.path.realpath(workdir) if workdir else config.runtime_home()
    ctx = {
        "workdir": workdir,
        "artifact_dir": artifact_dir,
        "runtime_home": config.runtime_home(),
        "repo": job.get("repo"),
    }

    handler = jobkinds.KINDS.get(job["kind"])
    error_text = ""
    if handler is None:
        code, artifacts, summary = 1, [], "unknown job kind: %s" % job["kind"]
    else:
        try:
            code, artifacts, summary = handler(job, ctx)
        except Exception:
            error_text = traceback.format_exc()
            code, artifacts, summary = 1, [], "handler raised: %s" % job["kind"]

    store.touch(job_id)
    verdict_path = os.path.join(artifact_dir, "verdict.md")
    with open(verdict_path, "w", encoding="utf-8") as handle:
        handle.write("# Verdict\n\n")
        handle.write("- job: %s\n- kind: %s\n- exit: %s\n- summary: %s\n" % (job_id, job["kind"], code, summary))
        for path in artifacts:
            handle.write("- artifact: %s (%s)\n" % (path, "present" if os.path.exists(path) else "missing"))
        if error_text:
            handle.write("\n```\n%s\n```\n" % error_text)

    ok = code == 0 and bool(artifacts) and all(os.path.exists(path) for path in artifacts)
    store.transition(
        job_id,
        ["running"],
        "verifying",
        ended_at=now(),
        exit_code=code,
        artifact_dir=artifact_dir,
        summary=summary,
    )
    if ok:
        store.transition(job_id, ["verifying"], "succeeded", verdict="ok")
    else:
        store.transition(
            job_id,
            ["verifying"],
            "failed",
            verdict="failed",
            error_class="handler_failed",
        )
        retry_or_block(store, store.get_job(job_id))

    store.conn.execute(
        "INSERT INTO runs(job_id, agent, model, exit_code, started_at, ended_at, transcript) "
        "VALUES(?,?,?,?,?,?,?)",
        (job_id, job["kind"], "none", code, job.get("started_at") or now(), now(), artifact_dir),
    )
    os.makedirs(config.logs_dir(), exist_ok=True)
    with open(os.path.join(config.logs_dir(), "job-%s.jsonl" % job_id), "a", encoding="utf-8") as handle:
        handle.write(
            json.dumps(
                {"ts": now(), "job": job_id, "kind": job["kind"], "state": store.get_job(job_id)["state"], "exit": code, "summary": summary},
                sort_keys=True,
            )
            + "\n"
        )

    if not os.environ.get("MIDE_RUNTIME_KEEP_WORKTREE"):
        current = store.get_job(job_id)
        remove_workspace(current)
        store.set_fields(job_id, worktree=None)
    return 0 if ok else 1
