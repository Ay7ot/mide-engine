"""The morning digest: one page the operator can read in under a minute."""
from __future__ import annotations

import time

from .store import utc_day

ORDER = ["succeeded", "running", "verifying", "queued", "blocked", "failed", "rejected"]


def _fmt(ts):
    if not ts:
        return "never"
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(ts)))


def _clean(value):
    text = str(value or "")
    return "".join(char for char in text if char in "\n\t" or ord(char) >= 32)


def render(store, day=None):
    day = day or utc_day()
    jobs = [
        job
        for job in store.list_jobs(limit=500)
        if utc_day(job.get("ended_at") or job["created_at"]) == day
    ]
    counts = {}
    for job in jobs:
        counts[job["state"]] = counts.get(job["state"], 0) + 1
    total = store.ledger_total(day)

    lines = ["# Mide runtime digest, %s" % day, ""]
    lines.append("Jobs today: %d, tokens recorded: %d." % (total["jobs"], total["tokens"]))
    lines.append("")
    lines.append("| state | count |")
    lines.append("|---|---|")
    for state in ORDER:
        lines.append("| %s | %d |" % (state, counts.get(state, 0)))
    lines.append("")

    blocked = [job for job in jobs if job["state"] == "blocked"]
    if blocked:
        lines.append("## Needs a decision")
        lines.append("")
        for job in blocked:
            lines.append(
                "- job %s, %s on %s: %s"
                % (
                    job["id"],
                    _clean(job["kind"]),
                    _clean(job["objective"]),
                    _clean(job.get("summary") or "no summary"),
                )
            )
        lines.append("")

    done = [job for job in jobs if job["state"] == "succeeded"]
    if done:
        lines.append("## Done")
        lines.append("")
        for job in done:
            lines.append("- job %s, %s: %s" % (job["id"], _clean(job["kind"]), _clean(job.get("summary") or "ok")))
        lines.append("")

    running = [job for job in jobs if job["state"] in ("running", "verifying")]
    if running:
        lines.append("## Running")
        lines.append("")
        for job in running:
            lines.append("- job %s, %s started %s" % (job["id"], _clean(job["kind"]), _fmt(job.get("started_at"))))
        lines.append("")

    if not jobs:
        lines.append("No jobs today. If an objective is active, that is a signal, not silence.")
        lines.append("")
    return "\n".join(lines)
