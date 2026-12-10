"""Job lifecycle rules shared by the tick and the executor.

Kept in one place so a failure from any path (launch, handler, abandonment)
gets the same retry-then-block behaviour. The executor must not import the
tick, so this module owns the rule and imports neither.
"""
from __future__ import annotations


def retry_or_block(store, job):
    """One automatic retry, then blocked. Caller re-reads the job after."""
    if int(job["attempt"]) < int(job["max_attempts"]):
        store.transition(job["id"], ["failed"], "queued", attempt=int(job["attempt"]) + 1)
        return "queued"
    store.transition(job["id"], ["failed"], "blocked")
    return "blocked"
