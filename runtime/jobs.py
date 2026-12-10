"""Job kinds. M0 ships two: a real read-only snapshot and a test fake.

A handler receives the job row and a context, and returns
(exit_code, artifact_paths, summary). It never decides success by itself; the
executor checks that every returned artifact exists.
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import subprocess
import time


def _run(cmd, cwd=None, timeout=30):
    try:
        proc = subprocess.run(
            cmd,
            cwd=cwd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
        )
        return {"cmd": cmd, "code": proc.returncode, "stdout": proc.stdout.strip(), "stderr": proc.stderr.strip()}
    except Exception as exc:  # missing binary, timeout, permission
        return {"cmd": cmd, "error": str(exc)}


def _meminfo():
    out = {}
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as handle:
            for line in handle:
                key, _, rest = line.partition(":")
                value = rest.strip().split(" ")[0]
                if value.isdigit():
                    out[key] = int(value)
    except OSError:
        pass
    return out


def health_snapshot(job, ctx):
    workdir = ctx["workdir"]
    artifact_dir = ctx["artifact_dir"]
    repo = job.get("repo")
    snapshot = {
        "collected_at": int(time.time()),
        "job": job["id"],
        "objective": job["objective"],
        "host": platform.node(),
        "repo": repo,
        "git": {},
        "disk": {},
        "memory": {},
        "load": list(os.getloadavg()),
        "agent_guard": None,
    }
    if repo:
        snapshot["git"]["head"] = _run(["git", "-C", workdir, "rev-parse", "HEAD"])
        snapshot["git"]["branch"] = _run(["git", "-C", workdir, "rev-parse", "--abbrev-ref", "HEAD"])
        snapshot["git"]["status"] = _run(["git", "-C", workdir, "status", "--porcelain"])
        snapshot["git"]["log"] = _run(["git", "-C", workdir, "log", "--oneline", "-5"])
    degraded = any(
        "error" in result or result.get("code") != 0 for result in snapshot["git"].values()
    )
    snapshot["degraded"] = degraded
    usage = shutil.disk_usage(ctx["runtime_home"])
    snapshot["disk"] = {
        "total_bytes": usage.total,
        "used_bytes": usage.used,
        "free_bytes": usage.free,
    }
    snapshot["memory"] = _meminfo()
    guard = os.environ.get("MIDE_RUNTIME_GUARD_STATUS", "/var/lib/agent-guard/last-status")
    if os.path.isfile(guard):
        try:
            with open(guard, "r", encoding="utf-8") as handle:
                snapshot["agent_guard"] = handle.read().strip()
        except OSError:
            snapshot["agent_guard"] = "unreadable"

    json_path = os.path.join(artifact_dir, "snapshot.json")
    with open(json_path, "w", encoding="utf-8") as handle:
        json.dump(snapshot, handle, indent=2, sort_keys=True)
        handle.write("\n")

    lines = [
        "# Health snapshot",
        "",
        "- job: %s" % job["id"],
        "- host: %s" % snapshot["host"],
        "- repo: %s" % (repo or "none"),
        "- load: %s" % ", ".join("%.2f" % value for value in snapshot["load"]),
        "- disk free: %.1f GiB" % (snapshot["disk"]["free_bytes"] / 1024.0 ** 3),
    ]
    if repo:
        head = snapshot["git"]["head"].get("stdout", "")
        lines.append("- head: %s" % (head or snapshot["git"]["head"].get("error", "unknown")))
        dirty = snapshot["git"]["status"].get("stdout", "")
        lines.append("- dirty files: %d" % (len(dirty.splitlines()) if dirty else 0))
    summary_path = os.path.join(artifact_dir, "summary.md")
    with open(summary_path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines) + "\n")

    return (
        1 if degraded else 0,
        [json_path, summary_path],
        ("degraded snapshot of %s" if degraded else "snapshot of %s") % (repo or snapshot["host"]),
    )


def fake(job, ctx):
    delay = float(os.environ.get("MIDE_RUNTIME_FAKE_SLEEP", "0"))
    if delay > 0:
        time.sleep(delay)
    code = int(os.environ.get("MIDE_RUNTIME_FAKE_EXIT", "0"))
    path = os.path.join(ctx["artifact_dir"], "fake.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("job %s exit %s\n" % (job["id"], code))
    return code, [path], "fake job exit %s" % code


KINDS = {
    "health-snapshot": health_snapshot,
    "fake": fake,
}
