"""The morning digest: one page the operator can read in under a minute."""
from __future__ import annotations

import os
import time
import unicodedata

from .store import utc_day

ORDER = ["succeeded", "running", "verifying", "queued", "blocked", "failed", "rejected"]

KIND_LABELS = {
    "ci-red": "CI failing",
    "pr-conflict": "conflicting PRs",
    "pr-waiting": "PRs waiting for review",
    "dirty-tree": "uncommitted changes",
    "behind-remote": "branch behind upstream",
    "detached-head": "detached HEAD",
}


def _fmt(ts):
    if not ts:
        return "never"
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(int(ts)))


def _clean(value):
    text = str(value or "")
    return "".join(char for char in text if char in "\n\t" or ord(char) >= 32)


def _md(value):
    text = _clean(value).replace("\n", " ").replace("\t", " ")
    kept = []
    for char in text:
        code = ord(char)
        if code < 32 or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029):
            continue
        if unicodedata.category(char) == "Cf":
            continue
        kept.append(char)
    text = "".join(kept)
    for char in ("\\", "|", "[", "]", "`", "*", "_", "<", ">"):
        text = text.replace(char, "\\" + char)
    return text


def _age(ts):
    if not ts:
        return "unknown"
    hours = max(0, int((time.time() - int(ts)) / 3600))
    return "%dh" % hours if hours < 48 else "%dd" % (hours // 24)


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

    opportunities = store.list_opportunities(limit=500)
    if opportunities:
        groups = {}
        for opp in opportunities:
            key = (opp["repo"], opp["kind"])
            group = groups.get(key)
            if group is None:
                groups[key] = {
                    "repo": opp["repo"],
                    "kind": opp["kind"],
                    "count": 1,
                    "score": opp["score"],
                    "title": opp["title"],
                    "first_seen": opp["first_seen"],
                }
            else:
                group["count"] += 1
                group["score"] = max(group["score"], opp["score"])
                group["first_seen"] = min(group["first_seen"], opp["first_seen"])
        lines.append("## Needs attention")
        lines.append("")
        total = store.count_open_opportunities()
        noun = "group" if len(groups) == 1 else "groups"
        thing = "opportunity" if total == 1 else "opportunities"
        lines.append("%d open %s across %d %s." % (total, thing, len(groups), noun))
        lines.append("")
        for group in sorted(groups.values(), key=lambda item: (-item["score"], item["repo"]))[:10]:
            name = _md(os.path.basename(group["repo"]))
            label = _md(KIND_LABELS.get(group["kind"], group["kind"]))
            if group["count"] == 1:
                lines.append(
                    "- [%.1f] %s: %s (%s)"
                    % (group["score"], name, _md(group["title"]), _age(group["first_seen"]))
                )
            else:
                lines.append(
                    "- [%.1f] %s: %d %s (oldest %s)"
                    % (group["score"], name, group["count"], label, _age(group["first_seen"]))
                )
        lines.append("")
        lines.append("Dismiss with `mide runtime dismiss <id>` or `--repo/--kind`.")
        lines.append("")

    errors = store.count_events("observer.error", time.time() - 86400)
    if errors:
        lines.append("Observer errors in the last 24h: %d" % errors)
        lines.append("")
    truncated = store.count_events("observer.truncated", time.time() - 86400)
    if truncated:
        lines.append("GitHub observation truncated in the last 24h: %d" % truncated)
        lines.append("")

    if blocked:
        lines.append("## Needs a decision")
        lines.append("")
        for job in blocked:
            lines.append(
                "- job %s, %s on %s: %s"
                % (
                    job["id"],
                    _md(job["kind"]),
                    _md(job["objective"]),
                    _md(job.get("summary") or "no summary"),
                )
            )
        lines.append("")

    done = [job for job in finished if job["state"] == "succeeded"]
    if done:
        lines.append("## Done")
        lines.append("")
        for job in done:
            lines.append("- job %s, %s: %s" % (job["id"], _md(job["kind"]), _md(job.get("summary") or "ok")))
        lines.append("")

    if running:
        lines.append("## Running")
        lines.append("")
        for job in running:
            lines.append("- job %s, %s started %s" % (job["id"], _md(job["kind"]), _fmt(job.get("started_at"))))
        lines.append("")

    if not admitted and not running:
        lines.append("No jobs today. If an objective is active, that is a signal, not silence.")
        lines.append("")
    return "\n".join(lines)
