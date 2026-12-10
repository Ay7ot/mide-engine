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
    all_jobs = store.list_jobs(limit=1000)
    admitted = [job for job in all_jobs if utc_day(job["created_at"]) == day]
    finished = [job for job in all_jobs if job.get("ended_at") and utc_day(job["ended_at"]) == day]
    running = [job for job in all_jobs if job["state"] in ("running", "verifying")]
    blocked = [job for job in all_jobs if job["state"] == "blocked"]
    counts = {}
    for job in admitted:
        counts[job["state"]] = counts.get(job["state"], 0) + 1
    total = store.ledger_total(day)

    lines = ["# Mide runtime digest, %s" % day, ""]
    lines.append("Admitted today (UTC): %d, tokens recorded: %d." % (total["jobs"], total["tokens"]))
    lines.append("")
    lines.append("| state | count |")
    lines.append("|---|---|")
    for state in ORDER:
        lines.append("| %s | %d |" % (state, counts.get(state, 0)))
    lines.append("")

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

    done = [job for job in finished if job["state"] == "succeeded"]
    if done:
        lines.append("## Done")
        lines.append("")
        for job in done:
            lines.append("- job %s, %s: %s" % (job["id"], _clean(job["kind"]), _clean(job.get("summary") or "ok")))
        lines.append("")

    if running:
        lines.append("## Running")
        lines.append("")
        for job in running:
            lines.append("- job %s, %s started %s" % (job["id"], _clean(job["kind"]), _fmt(job.get("started_at"))))
        lines.append("")

    if not admitted and not running:
        lines.append("No jobs today. If an objective is active, that is a signal, not silence.")
        lines.append("")
    return "\n".join(lines)
