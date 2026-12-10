"""Command line for the runtime: init, tick, status, jobs, pause, report."""
from __future__ import annotations

import argparse
import json
import os
import re
import sqlite3
import subprocess
import sys
import time

from . import VERSION
from . import brief
from . import config
from . import digest
from . import executor
from . import jobs as jobkinds
from . import observers
from . import policy as policymod
from . import tick
from .store import InvalidTransition, Store, utc_day
from .systemd import RealSystem, is_valid_unit, systemctl, unit_name


def _open(init=True):
    if not init:
        path = config.db_path()
        if not os.path.exists(path):
            raise RuntimeError("runtime store not found: run 'mide runtime init'")
        store = Store(path, create=False)
        store.check()
        return store
    config.ensure_dirs()
    store = Store(config.db_path())
    store.init()
    return store


def _policy():
    return policymod.load(config.policy_path(), set(jobkinds.KINDS))


def _fmt(ts):
    if not ts:
        return "never"
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(ts)))


def cmd_init(args):
    config.ensure_dirs()
    store = _open()
    store.close()
    path = config.policy_path()
    if not os.path.exists(path):
        policymod.write_default(path)
        print("policy: created %s" % path)
    else:
        print("policy: %s" % path)
    print("store: %s" % config.db_path())
    print("runtime: %s" % config.runtime_home())
    return 0


def cmd_policy_check(args):
    policy = _policy()
    print("ok: %d objective(s)" % len(policy["objectives"]))
    return 0


def cmd_tick(args):
    store = _open()
    try:
        policy = _policy()
        result = tick.run_tick(store, policy, RealSystem())
    finally:
        store.close()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def _status(store, policy):
    last = store.last_tick()
    nowts = int(time.time())
    counts = {}
    for job in store.list_jobs(limit=1000):
        counts[job["state"]] = counts.get(job["state"], 0) + 1
    day = utc_day()
    objectives = []
    for obj in policy["objectives"]:
        jobs_for_obj = store.list_jobs(objective=obj["name"], limit=200)
        open_jobs = [job for job in jobs_for_obj if job["state"] in ("queued", "running", "verifying", "blocked")]
        last_job = max((job["created_at"] for job in jobs_for_obj), default=None)
        objectives.append(
            {
                "name": obj["name"],
                "status": obj["status"],
                "max_level": obj["max_level"],
                "open_jobs": len(open_jobs),
                "last_job_at": last_job,
                "ledger": store.ledger(day, obj["name"]),
            }
        )
    return {
        "version": VERSION,
        "mode": tick.mode_of(policy),
        "day": utc_day(),
        "last_tick": last["ts"] if last else None,
        "last_tick_age_seconds": (nowts - int(last["ts"])) if last else None,
        "jobs": counts,
        "today": store.ledger_total(day),
        "opportunities": store.count_open_opportunities(),
        "objectives": objectives,
        "store": config.db_path(),
        "policy": config.policy_path(),
    }


def cmd_status(args):
    store = _open(init=False)
    try:
        policy = _policy()
        data = _status(store, policy)
    finally:
        store.close()
    if args.json:
        print(json.dumps(data, indent=2, sort_keys=True))
        return 0
    print("mode: %s" % data["mode"])
    print("last tick: %s (%s)" % (_fmt(data["last_tick"]), "age %ss" % data["last_tick_age_seconds"] if data["last_tick_age_seconds"] is not None else "never"))
    print("today (UTC %s): %d jobs, %d tokens" % (data["day"], data["today"]["jobs"], data["today"]["tokens"]))
    print("open opportunities: %d" % data["opportunities"])
    for state, count in sorted(data["jobs"].items()):
        print("  %-10s %d" % (state, count))
    for obj in data["objectives"]:
        print("objective %s: %s, level %d, open %d" % (obj["name"], obj["status"], obj["max_level"], obj["open_jobs"]))
    return 0


def cmd_jobs(args):
    store = _open(init=False)
    try:
        states = [args.state] if args.state else None
        rows = store.list_jobs(states=states, limit=args.limit)
    finally:
        store.close()
    for job in rows:
        print(
            "%4d  %-10s %-16s %-24s attempt %s/%s  %s"
            % (
                job["id"],
                job["state"],
                job["kind"],
                job["objective"],
                job["attempt"],
                job["max_attempts"],
                _fmt(job["created_at"]),
            )
        )
    return 0


def cmd_job(args):
    store = _open(init=False)
    try:
        job = store.get_job(args.id)
    finally:
        store.close()
    if job is None:
        print("no such job: %s" % args.id, file=sys.stderr)
        return 1
    print(json.dumps(job, indent=2, sort_keys=True))
    return 0


def cmd_enqueue(args):
    store = _open()
    try:
        policy = _policy()
        obj = policymod.objective(policy, args.objective)
        if obj is None:
            raise RuntimeError("unknown objective: %s" % args.objective)
        if args.kind not in jobkinds.KINDS:
            raise RuntimeError("unknown kind: %s" % args.kind)
        repo = args.repo
        if repo is not None:
            if not os.path.isabs(repo):
                raise RuntimeError("--repo must be an absolute path")
            probe = subprocess.run(
                ["git", "-C", repo, "rev-parse", "--git-dir"],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            if probe.returncode != 0:
                raise RuntimeError("not a git repository: %s" % repo)
        job_id = store.enqueue(args.objective, args.kind, repo=repo, level=0)
    finally:
        store.close()
    print("queued job %s" % job_id)
    return 0


def _acquire_wait(store, holder, ttl, timeout=10.0):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if store.acquire_lock("tick", holder, ttl):
            return True
        time.sleep(0.1)
    return False


def cmd_unblock(args):
    store = _open()
    try:
        job = store.get_job(args.id)
        if job is None:
            print("no such job: %s" % args.id, file=sys.stderr)
            return 1
        if job["state"] != "blocked":
            print("job %s is %s, not blocked" % (args.id, job["state"]), file=sys.stderr)
            return 1
        unit = job.get("unit") if is_valid_unit(job.get("unit")) else unit_name(job["id"])
        active = RealSystem().is_active(unit)
        if active is not False:
            print("job %s unit %s is still active; stop it before unblocking" % (args.id, unit), file=sys.stderr)
            return 1
        store.transition(
            args.id,
            ["blocked"],
            "queued",
            attempt=1,
            error_class=None,
            verdict=None,
            summary="unblocked by operator",
        )
    finally:
        store.close()
    print("queued job %s" % args.id)
    return 0


def cmd_pause(args):
    os.makedirs(config.runtime_home(), exist_ok=True)
    with open(config.pause_flag(), "w", encoding="utf-8") as handle:
        handle.write("paused %s\n" % _fmt(int(time.time())))
    store = _open()
    system = RealSystem()
    holder = "pause-%s" % os.getpid()
    acquired = _acquire_wait(store, holder, 60)
    stopped = []
    stuck = []

    def stop_pass():
        for job in store.list_jobs(states=["running", "verifying"], limit=100):
            unit = job.get("unit") if is_valid_unit(job.get("unit")) else unit_name(job["id"])
            system.stop_unit(unit)
            if system.is_active(unit) is not False:
                stuck.append(job["id"])
                continue
            try:
                store.transition(job["id"], [job["state"]], "failed", ended_at=int(time.time()), error_class="paused", verdict="failed", summary="paused by operator")
                store.transition(job["id"], ["failed"], "queued", attempt=int(job["attempt"]))
                store.set_fields(job["id"], unit=None, started_at=None, heartbeat_at=None)
                stopped.append(job["id"])
            except InvalidTransition:
                continue

    try:
        stop_pass()
        time.sleep(0.5)
        stop_pass()
    finally:
        if acquired:
            store.release_lock("tick", holder)
        store.close()
    if not acquired:
        print("warning: a tick did not release the lock; a unit may have started before the pause", file=sys.stderr)
    if stuck:
        print("warning: %d job(s) could not be stopped and are still running" % len(set(stuck)), file=sys.stderr)
    print("paused; stopped %d running job(s)" % len(stopped))
    return 0


def cmd_resume(args):
    try:
        os.unlink(config.pause_flag())
    except FileNotFoundError:
        pass
    print("resumed")
    return 0


def cmd_report(args):
    if args.date and not re.match(r"^\d{4}-\d{2}-\d{2}$", args.date):
        raise RuntimeError("--date must be YYYY-MM-DD")
    store = _open(init=False)
    try:
        day = args.date or utc_day()
        text = digest.render(store, day)
    finally:
        store.close()
    os.makedirs(config.reports_dir(), exist_ok=True)
    path = os.path.join(config.reports_dir(), "%s-digest.md" % day)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    print(text)
    print("written: %s" % path)
    return 0


SERVICE = """# Managed by mide. Do not edit; run 'mide runtime install'.
[Unit]
Description=Mide autonomous runtime tick

[Service]
Type=oneshot
ExecStart={python} {entry} tick
TimeoutStartSec=600
Environment=MIDE_HOME={mide}
Environment=MIDE_DATA={data}
Environment=MIDE_RUNTIME_HOME={runtime}
Nice=10
"""

TIMER = """# Managed by mide. Do not edit; run 'mide runtime install'.
[Unit]
Description=Mide runtime tick every 2 minutes

[Timer]
OnCalendar=*:0/2
AccuracySec=1s
Persistent=true
Unit=mide-runtime.service

[Install]
WantedBy=timers.target
"""


def _write_managed(path, content):
    if os.path.islink(path):
        raise RuntimeError("refusing to write through a symlink: %s" % path)
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as handle:
            first = handle.readline()
        if not first.startswith("# Managed by mide"):
            raise RuntimeError("refusing to overwrite unowned file: %s" % path)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(content)


def cmd_brief(args):
    store = _open(init=False)
    try:
        policy = _policy()
        text = brief.render_brief(store, policy)
        data = brief.brief_data(store, policy)
        if args.json:
            print(json.dumps(data, indent=2, sort_keys=True))
        else:
            print(text, end="")
        try:
            brief.write_brief(store, policy)
        except OSError as exc:
            print("warning: could not write the brief: %s" % exc, file=sys.stderr)
    finally:
        store.close()
    return 0


def cmd_observe(args):
    store = _open()
    holder = "observe-%s" % os.getpid()
    acquired = _acquire_wait(store, holder, 180, timeout=5.0)
    if not acquired:
        store.close()
        print("a tick is running; try again", file=sys.stderr)
        return 1
    try:
        policy = _policy()
        result = observers.observe(store, policy, int(time.time()), force=args.force)
    finally:
        store.release_lock("tick", holder)
        store.close()
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0


def cmd_dismiss(args):
    store = _open()
    try:
        if args.id is not None:
            changed = store.dismiss_opportunity(args.id)
        elif args.repo or args.kind:
            changed = store.dismiss_matching(args.repo, args.kind)
        else:
            changed = 0
    finally:
        store.close()
    if not changed:
        print("no matching open opportunity", file=sys.stderr)
        return 1
    print("dismissed %d opportunity(ies)" % changed)
    return 0


def cmd_install(args):
    _policy()
    check = _open()
    check.close()
    config.ensure_dirs()
    paths = {
        "MIDE_HOME": config.mide_home(),
        "MIDE_DATA": config.data_home(),
        "MIDE_RUNTIME_HOME": config.runtime_home(),
        "entry": config.entry_script(),
        "python": sys.executable,
    }
    for label, value in paths.items():
        bad = any(char.isspace() or char in "%\\" or ord(char) < 32 for char in value)
        if bad:
            raise RuntimeError("%s contains a character that cannot be written to a unit: %s" % (label, value))
    units = config.unit_dir()
    os.makedirs(units, exist_ok=True)
    service = SERVICE.format(
        python=sys.executable,
        entry=config.entry_script(),
        mide=config.mide_home(),
        data=config.data_home(),
        runtime=config.runtime_home(),
    )
    _write_managed(os.path.join(units, "mide-runtime.service"), service)
    _write_managed(os.path.join(units, "mide-runtime.timer"), TIMER)
    reload_proc = systemctl(["daemon-reload"])
    if reload_proc.returncode != 0:
        print("systemctl daemon-reload failed: %s" % reload_proc.stderr.strip(), file=sys.stderr)
        return 1
    enable_proc = systemctl(["enable", "--now", "mide-runtime.timer"])
    if enable_proc.returncode != 0:
        print("systemctl enable failed: %s" % enable_proc.stderr.strip(), file=sys.stderr)
        return 1
    print("installed: %s" % units)
    print("the timer is now enabled; use 'mide runtime pause' to stop work")
    return 0


def cmd_uninstall(args):
    units = config.unit_dir()
    systemctl(["disable", "--now", "mide-runtime.timer"])
    for name in ("mide-runtime.timer", "mide-runtime.service"):
        path = os.path.join(units, name)
        if not os.path.exists(path):
            continue
        with open(path, "r", encoding="utf-8") as handle:
            first = handle.readline()
        if first.startswith("# Managed by mide"):
            os.unlink(path)
        else:
            print("kept unowned file: %s" % path)
    systemctl(["daemon-reload"])
    print("uninstalled")
    return 0


def cmd_job_run(args):
    store = _open()
    try:
        policy = _policy()
        code = executor.job_run(store, policy, args.job)
    finally:
        store.close()
    return code


def build_parser():
    parser = argparse.ArgumentParser(prog="mide runtime", description="Mide autonomous runtime")
    parser.add_argument("--version", action="version", version=VERSION)
    sub = parser.add_subparsers(dest="command")

    p = sub.add_parser("init", help="create the store, directories and a default policy")
    p.set_defaults(func=cmd_init)

    p = sub.add_parser("policy-check", help="validate the policy file")
    p.set_defaults(func=cmd_policy_check)

    p = sub.add_parser("tick", help="run one scheduler tick")
    p.add_argument("--once", action="store_true", help="accepted for clarity; a tick is always one pass")
    p.set_defaults(func=cmd_tick)

    p = sub.add_parser("status", help="show runtime state")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_status)

    p = sub.add_parser("jobs", help="list jobs")
    p.add_argument("--state")
    p.add_argument("--limit", type=int, default=30)
    p.set_defaults(func=cmd_jobs)

    p = sub.add_parser("job", help="show one job as JSON")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_job)

    p = sub.add_parser("enqueue", help="queue a job manually")
    p.add_argument("--objective", required=True)
    p.add_argument("--kind", required=True)
    p.add_argument("--repo")
    p.set_defaults(func=cmd_enqueue)

    p = sub.add_parser("pause", help="stop scheduling and stop running jobs")
    p.set_defaults(func=cmd_pause)

    p = sub.add_parser("unblock", help="requeue a blocked job after a human decision")
    p.add_argument("id", type=int)
    p.set_defaults(func=cmd_unblock)

    p = sub.add_parser("resume", help="clear the pause flag")
    p.set_defaults(func=cmd_resume)

    p = sub.add_parser("report", help="write and print the digest")
    p.add_argument("--date")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("brief", help="one-screen brief for the mobile client")
    p.add_argument("--json", action="store_true")
    p.set_defaults(func=cmd_brief)

    p = sub.add_parser("observe", help="run observers now")
    p.add_argument("--force", action="store_true")
    p.set_defaults(func=cmd_observe)

    p = sub.add_parser("dismiss", help="dismiss an open opportunity")
    p.add_argument("id", type=int, nargs="?")
    p.add_argument("--repo")
    p.add_argument("--kind")
    p.set_defaults(func=cmd_dismiss)

    p = sub.add_parser("install", help="install and start the systemd user timer")
    p.set_defaults(func=cmd_install)

    p = sub.add_parser("uninstall", help="stop and remove the timer")
    p.set_defaults(func=cmd_uninstall)

    p = sub.add_parser("job-run", help="internal: run one job inside its unit")
    p.add_argument("--job", type=int, required=True)
    p.set_defaults(func=cmd_job_run)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "func", None):
        parser.print_help()
        return 2
    try:
        return args.func(args)
    except (policymod.PolicyError, RuntimeError, InvalidTransition, sqlite3.DatabaseError) as exc:
        print("mide runtime: %s" % exc, file=sys.stderr)
        return 1
