"""Policy loading and the autonomy gate.

The policy file is the only place that grants autonomy. It is validated
strictly: unknown keys are rejected so a typo cannot silently widen a cap, and
a missing or malformed file fails closed.
"""
from __future__ import annotations

import json
import os

DEFAULT_CAPS = {
    "max_concurrent": 2,
    "max_jobs_per_day": 20,
    "max_jobs_per_objective_per_day": 6,
    "max_tokens_per_day": 2000000,
    "max_tokens_per_job": 300000,
    "max_runtime_seconds": 2700,
    "memory_max_bytes": 6442450944,
    "memory_swap_max_bytes": 1073741824,
    "cpu_quota_percent": 200,
    "tasks_max": 512,
    "stale_after_seconds": 240,
    "reconcile_grace_seconds": 60,
}

ALLOWED_TOP = {"version", "mode", "caps", "objectives"}
ALLOWED_OBJ = {"name", "status", "max_level", "repos", "schedule", "tokens_per_day", "jobs_per_day"}
ALLOWED_SCHEDULE = {"kind", "every_minutes", "repo"}
STATUSES = {"active", "paused", "completed", "cancelled"}
LEVELS = {0, 1, 2, 3, 4}

# Hard ceiling enforced in code, independent of what an objective grants.
# Raise this only when the sandbox for the next level exists.
RUNTIME_MAX_LEVEL = 1

# Upper bounds so a typo cannot remove the runaway control. Zero means "no
# per-objective cap" for an objective field, and "no allowance" for a global
# cap; the two are deliberately different and documented in the runbook.
MAX_CAPS = {
    "max_concurrent": 8,
    "max_jobs_per_day": 200,
    "max_jobs_per_objective_per_day": 100,
    "max_tokens_per_day": 10000000,
    "max_tokens_per_job": 2000000,
    "max_runtime_seconds": 14400,
    "memory_max_bytes": 17179869184,
    "memory_swap_max_bytes": 4294967296,
    "cpu_quota_percent": 400,
    "tasks_max": 4096,
    "stale_after_seconds": 3600,
    "reconcile_grace_seconds": 600,
}


class PolicyError(Exception):
    pass


def _require_int(value, where, minimum=0, maximum=None):
    if isinstance(value, bool) or not isinstance(value, int):
        raise PolicyError("%s must be an integer" % where)
    if value < minimum:
        raise PolicyError("%s must be >= %d" % (where, minimum))
    if maximum is not None and value > maximum:
        raise PolicyError("%s must be <= %d" % (where, maximum))
    return value


def _require_abs_path(value, where):
    if not isinstance(value, str) or not value:
        raise PolicyError("%s must be a non-empty string" % where)
    if not os.path.isabs(value):
        raise PolicyError("%s must be an absolute path: %s" % (where, value))
    return value


def default_policy():
    return {
        "version": 1,
        "mode": "run",
        "caps": dict(DEFAULT_CAPS),
        "objectives": [],
    }


def validate(policy, kinds):
    if not isinstance(policy, dict):
        raise PolicyError("policy must be a JSON object")
    unknown = set(policy) - ALLOWED_TOP
    if unknown:
        raise PolicyError("unknown policy keys: %s" % ", ".join(sorted(unknown)))
    if policy.get("version") != 1:
        raise PolicyError("version must be 1")
    if policy.get("mode") not in ("run", "pause"):
        raise PolicyError("mode must be 'run' or 'pause'")

    caps = policy.get("caps", {})
    if not isinstance(caps, dict):
        raise PolicyError("caps must be an object")
    unknown = set(caps) - set(DEFAULT_CAPS)
    if unknown:
        raise PolicyError("unknown caps keys: %s" % ", ".join(sorted(unknown)))
    merged = dict(DEFAULT_CAPS)
    merged.update(caps)
    for key, value in merged.items():
        minimum = 1 if key in (
            "max_concurrent",
            "max_runtime_seconds",
            "stale_after_seconds",
            "memory_max_bytes",
            "cpu_quota_percent",
            "tasks_max",
        ) else 0
        _require_int(value, "caps.%s" % key, minimum, MAX_CAPS[key])
    if merged["max_runtime_seconds"] < 1:
        raise PolicyError("caps.max_runtime_seconds must be >= 1")

    objectives = policy.get("objectives", [])
    if not isinstance(objectives, list):
        raise PolicyError("objectives must be a list")
    seen = set()
    normalized = []
    for index, obj in enumerate(objectives):
        where = "objectives[%d]" % index
        if not isinstance(obj, dict):
            raise PolicyError("%s must be an object" % where)
        unknown = set(obj) - ALLOWED_OBJ
        if unknown:
            raise PolicyError("%s has unknown keys: %s" % (where, ", ".join(sorted(unknown))))
        name = obj.get("name")
        if not isinstance(name, str) or not name:
            raise PolicyError("%s.name must be a non-empty string" % where)
        if name in seen:
            raise PolicyError("duplicate objective name: %s" % name)
        seen.add(name)
        status = obj.get("status", "active")
        if not isinstance(status, str) or status not in STATUSES:
            raise PolicyError("%s.status must be one of %s" % (where, ", ".join(sorted(STATUSES))))
        level = obj.get("max_level", 0)
        if isinstance(level, bool) or not isinstance(level, int) or level not in LEVELS:
            raise PolicyError("%s.max_level must be 0..4" % where)
        repos = obj.get("repos", [])
        if not isinstance(repos, list):
            raise PolicyError("%s.repos must be a list" % where)
        for repo_index, repo in enumerate(repos):
            _require_abs_path(repo, "%s.repos[%d]" % (where, repo_index))
        schedule = obj.get("schedule", [])
        if not isinstance(schedule, list):
            raise PolicyError("%s.schedule must be a list" % where)
        norm_schedule = []
        for sched_index, entry in enumerate(schedule):
            swhere = "%s.schedule[%d]" % (where, sched_index)
            if not isinstance(entry, dict):
                raise PolicyError("%s must be an object" % swhere)
            unknown = set(entry) - ALLOWED_SCHEDULE
            if unknown:
                raise PolicyError("%s has unknown keys: %s" % (swhere, ", ".join(sorted(unknown))))
            kind = entry.get("kind")
            if not isinstance(kind, str) or kind not in kinds:
                raise PolicyError("%s.kind must be one of %s" % (swhere, ", ".join(sorted(kinds))))
            every = _require_int(entry.get("every_minutes"), "%s.every_minutes" % swhere, 1, 525600)
            repo = entry.get("repo")
            if repo is not None:
                _require_abs_path(repo, "%s.repo" % swhere)
            norm_schedule.append({"kind": kind, "every_minutes": every, "repo": repo})
        normalized.append(
            {
                "name": name,
                "status": status,
                "max_level": level,
                "repos": list(repos),
                "schedule": norm_schedule,
                "tokens_per_day": _require_int(obj.get("tokens_per_day", 0), "%s.tokens_per_day" % where, 0, 10000000),
                "jobs_per_day": _require_int(obj.get("jobs_per_day", 0), "%s.jobs_per_day" % where, 0, 100),
            }
        )

    out = dict(policy)
    out["caps"] = merged
    out["objectives"] = normalized
    return out


def load(path, kinds):
    if not os.path.isfile(path):
        raise PolicyError("policy file not found: %s (run 'mide runtime init')" % path)
    try:
        with open(path, "r", encoding="utf-8") as handle:
            raw = json.load(handle)
    except (OSError, ValueError) as exc:
        raise PolicyError("cannot read policy %s: %s" % (path, exc))
    return validate(raw, kinds)


def write_default(path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "x", encoding="utf-8") as handle:
        json.dump(default_policy(), handle, indent=2, sort_keys=True)
        handle.write("\n")
    return path


def caps(policy):
    return policy["caps"]


def objective(policy, name):
    for obj in policy["objectives"]:
        if obj["name"] == name:
            return obj
    return None


def level_allowed(obj, level, ceiling=None):
    if obj is None:
        return False
    limit = int(obj["max_level"])
    if ceiling is not None:
        limit = min(limit, int(ceiling))
    return int(level) <= limit
