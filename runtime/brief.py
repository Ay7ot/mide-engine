"""A one-screen brief for the mobile client.

The operator reads this on a phone. Lead with what needs a decision, keep it
under about ten lines, and leave the detail to `mide runtime report`.
"""
from __future__ import annotations

import os
import tempfile
import time
import unicodedata

from . import config
from .digest import KIND_LABELS
from .store import utc_day

TOP_GROUPS = 3


def _age(ts, now_ts):
    if not ts:
        return "unknown"
    hours = max(0, int((int(now_ts) - int(ts)) / 3600))
    return "%dh" % hours if hours < 48 else "%dd" % (hours // 24)


def _one_line(value):
    text = str(value or "")
    kept = []
    for char in text:
        code = ord(char)
        if char in "\n\t":
            kept.append(" ")
        elif code < 32 or 0x7F <= code <= 0x9F or code in (0x2028, 0x2029):
            continue
        elif unicodedata.category(char) == "Cf":
            continue
        else:
            kept.append(char)
    return "".join(kept).strip()


def _next_due(store, policy, clock):
    best = None
    for objective in policy["objectives"]:
        if objective["status"] != "active":
            continue
        for entry in objective["schedule"]:
            last = store.last_job_at(objective["name"], entry["kind"])
            # Never run means due now, matching schedule_due.
            due = (int(last) + entry["every_minutes"] * 60) if last is not None else int(clock)
            delta = due - int(clock)
            if best is None or delta < best[0]:
                best = (delta, objective["name"])
    if best is None:
        return "nothing scheduled"
    if best[0] <= 0:
        return "%s due now" % best[1]
    if best[0] < 3600:
        return "%s in %dm" % (best[1], best[0] // 60)
    return "%s in %dh" % (best[1], best[0] // 3600)


def brief_data(store, policy, ts=None):
    clock = int(ts or time.time())
    mode = "paused" if (os.path.exists(config.pause_flag()) or policy.get("mode") == "pause") else "run"
    day = utc_day(clock)
    ledger = store.ledger_total(day)
    errors = store.count_events("observer.error", clock - 86400)
    top = store.opportunity_groups(TOP_GROUPS)

    return {
        "mode": mode,
        "day": day,
        "clock": clock,
        "open": store.count_open_opportunities(),
        "jobs": ledger["jobs"],
        "errors": errors,
        "top": top,
        "next": _next_due(store, policy, clock),
    }


def render_brief(store, policy, ts=None):
    data = brief_data(store, policy, ts)
    stamp = time.strftime("%Y-%m-%d %H:%MZ", time.gmtime(data["clock"]))
    lines = ["MIDE %s, %s, %d open" % (stamp, data["mode"], data["open"])]
    lines.append("Today: %d jobs, %d observer errors" % (data["jobs"], data["errors"]))
    if data["top"]:
        lines.append("Needs you:")
        for group in data["top"]:
            name = _one_line(os.path.basename(group["repo"].rstrip("/")) or group["repo"])
            label = _one_line(KIND_LABELS.get(group["kind"], group["kind"]))
            older = _age(group["first_seen"], data["clock"])
            if group["count"] == 1:
                lines.append("- %s: %s (%s)" % (name, _one_line(group["title"]), older))
            else:
                lines.append("- %s: %d %s (oldest %s)" % (name, group["count"], label, older))
    else:
        lines.append("Needs you: nothing.")
    lines.append("Next: %s" % data["next"])
    lines.append("Detail: mide runtime report")
    return "\n".join(lines) + "\n"


def write_brief(store, policy, ts=None):
    path = os.path.join(config.reports_dir(), "latest-brief.md")
    os.makedirs(config.reports_dir(), exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=".latest-brief-", suffix=".tmp", dir=config.reports_dir())
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(render_brief(store, policy, ts))
        os.replace(tmp, path)
    except OSError:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise
    return path
