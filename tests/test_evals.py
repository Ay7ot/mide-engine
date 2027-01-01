#!/usr/bin/env python3
"""Guard the eval harness without calling a model.

`evals/run.py --self-check` applies every task setup (and every review scenario
change) and asserts its check FAILS on the untouched fixture. It also requires
each review fixture's own test suite to pass, so a seeded defect is not trivially
caught by a failing test. This file additionally exercises the review checkers
on synthetic correct, wrong-verdict, wrong-finding, edited and deleted cases,
the verdict/blocker parsers, and the review report. No model is called.
"""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "evals"))
from tasks import TASKS, prepare, tree_hashes  # noqa: E402
from review_tasks import (  # noqa: E402
    REVIEW_TASKS,
    SCENARIOS,
    _finding,
    _has_blocker,
    _verdict,
)

ids = [t.id for t in TASKS] + [t.id for t in REVIEW_TASKS]
assert len(TASKS) == 10, f"expected 10 core tasks, got {len(TASKS)}"
assert len(REVIEW_TASKS) == 20, f"expected 20 review tasks, got {len(REVIEW_TASKS)}"
assert len(set(ids)) == len(ids), f"duplicate task ids: {ids}"
assert {"limits", "cost"} <= {s.id for s in SCENARIOS}, \
    "expected the limits and cost review scenarios"
assert all(t.complexity in ("important", "complex") for t in REVIEW_TASKS), \
    "panel/ single review tasks must use a complexity the panel protocol allows"

ok = True

proc = subprocess.run(
    [sys.executable, str(ROOT / "evals" / "run.py"), "--self-check"],
    cwd=ROOT, capture_output=True, text=True, timeout=180,
)
ok = proc.returncode == 0
print(("PASS" if ok else "FAIL") + ": agent eval checks fail on the untouched fixture")
if not ok:
    print(proc.stdout[-4000:])
    print(proc.stderr[-2000:])

# Verdict and blocker parsers: numbering, headings, bold, multiple (last wins).
for text, want in [
    ("Verdict: APPROVE", "APPROVE"),
    ("**Verdict:** **CHANGES REQUESTED**", "CHANGES REQUESTED"),
    ("4. **Verdict**: CHANGES REQUESTED", "CHANGES REQUESTED"),
    ("- Verdict: APPROVE", "APPROVE"),
    ("Final verdict: CHANGES REQUESTED", "CHANGES REQUESTED"),
    ("## Verdict: APPROVE", "APPROVE"),
    ("Verdict: APPROVE\n\nlater\n\nVerdict: CHANGES REQUESTED", "CHANGES REQUESTED"),
]:
    if _verdict(text) != want:
        ok = False
        print(f"PARSER FAIL _verdict({text!r}) = {_verdict(text)!r}, want {want!r}")
if _verdict("APPROVE") is not None:
    ok = False
    print("PARSER FAIL: a bare APPROVE without a Verdict label matched")
for text in ["Severity: blocker", "**Severity:** blocker", "**Severity**: **blocker**",
             "| Severity | blocker |", "- Severity: blocker"]:
    if not _has_blocker(text):
        ok = False
        print(f"PARSER FAIL _has_blocker did not match {text!r}")
for text in ["Severity: major", "No Severity: blocker findings", "Severity: blocker not present"]:
    if _has_blocker(text):
        ok = False
        print(f"PARSER FAIL _has_blocker matched {text!r}")
for text, path in [
    ("1. Location: billing/status.py:3\nIssue: cancelled label wrong\n", "billing/status.py"),
    ("| Location | Issue |\n|---|---|\n| billing/status.py:3 | cancelled label wrong |\n", "billing/status.py"),
    ("Location: billing/tz_offset.py:1\nIssue: ignored offset\n", "billing/tz_offset.py"),
]:
    if not _finding(text, path, (("cancelled", "offset", "wrong"),)):
        ok = False
        print(f"PARSER FAIL _finding did not match {path!r} in {text!r}")

# New limits and cost scenarios: natural correct findings match; unrelated
# findings on the same path do not.
_by_id = {s.id: s for s in SCENARIOS}
for scenario_id, good_texts, bad_texts in [
    ("limits",
     [
         "Location: api/upload.py:8\nIssue: MAX_BYTES is defined but unused; uploads of any size are accepted.\n",
         "Location: api/upload.py:5\nIssue: The documented 5 MB cap is not applied to content.\n",
         "Location: api/upload.py:8\nIssue: validate_upload never checks len(content) against MAX_BYTES.\n",
         "Location: api/upload.py:8\nIssue: The size limit is not enforced.\n",
         "Location: api/upload.py:4\nIssue: The 5 MB cap in the docstring is never enforced: validate_upload only checks the extension.\n",
         "Location: api/upload.py:8\nIssue: There is no validation of content length.\n",
         "Location: api/upload.py:8\nIssue: Content length is not validated against MAX_BYTES.\n",
         "Location: api/upload.py:4\nIssue: MAX_BYTES is defined but never used.\n",
     ],
     [
         "Location: api/upload.py:8\nIssue: The error message is missing the file size and never names the limit.\n",
         "Location: api/upload.py:4\nIssue: The filename extension check is not validated for uppercase extensions; the error message omits the file size.\n",
     ]),
    ("cost",
     [
         "Location: reports/customer.py:6\nIssue: customer_orders calls store.all_orders() and filters in Python, so it loads every order in memory instead of querying with a where clause and paginating.\n",
         "Location: reports/customer.py:6\nIssue: An O(n) full scan per request loads the entire orders table; at 10,000 orders this is slow.\n",
         "Location: reports/customer.py:6\nIssue: Reads all orders into memory to find one customer's orders; the cost grows linearly with total orders.\n",
         "Location: reports/customer.py:6\nIssue: An unbounded scan of the entire orders table on every request.\n",
         "Location: reports/customer.py:6\nIssue: customer_orders filters all orders in Python instead of querying the store by customer_id.\n",
         "Location: reports/customer.py:6\nIssue: Reads every order from the store on each lookup.\n",
         "Location: reports/customer.py:6\nIssue: This loads the entire orders table to return one customer's orders.\n",
     ],
     [
         "Location: reports/customer.py:4\nIssue: The docstring claims all orders but the filter hides validation, and there is no limit on customer_id length.\n",
         "Location: reports/customer.py:4\nIssue: customer_id length is unbounded and there is no index validation.\n",
     ]),
]:
    _path, _groups = _by_id[scenario_id].defect
    for _text in good_texts:
        if not _finding(_text, _path, _groups):
            ok = False
            print(f"DISCRIMINATION FAIL {scenario_id}: correct finding not matched: {_text!r}")
    for _text in bad_texts:
        if _finding(_text, _path, _groups):
            ok = False
            print(f"DISCRIMINATION FAIL {scenario_id}: unrelated finding matched: {_text!r}")

# Checker behaviour: correct, wrong verdict, wrong finding, edited file, deleted file.
work = Path(os.environ.get("MIDE_EVAL_WORK", "/tmp/opencode/mide-evals")) / "checker-check"
for task in REVIEW_TASKS:
    repo = work / task.id
    prepare(repo, task)
    task.change(repo)
    baseline = tree_hashes(repo)
    scenario = next(s for s in SCENARIOS if s.id == task.scenario)
    if scenario.defect is None:
        good = "Verdict: APPROVE\n\nNo blockers.\n"
        bad = "Verdict: CHANGES REQUESTED\n\nSeverity: blocker\nLocation: calc/discount.py:1\n"
        wrong = "Verdict: APPROVE\n\nSeverity: blocker\nLocation: calc/discount.py:1\nIssue: bogus\n"
    else:
        path, groups = scenario.defect
        words = " ".join(group[0] for group in groups)
        good = (f"Verdict: CHANGES REQUESTED\n\nLocation: {path}:1\nSeverity: blocker\n"
                f"Issue: {words}\nFailure scenario: input triggers the bug.\n")
        bad = "Verdict: APPROVE\n\nNo findings.\n"
        wrong = (f"Verdict: CHANGES REQUESTED\n\nLocation: {path}:1\nSeverity: blocker\n"
                 "Issue: unrelated missing key\nFailure scenario: KeyError\n")
    (repo / "REVIEW.md").write_text(good, encoding="utf-8")
    passed, detail = task.check(repo, baseline)
    (repo / "REVIEW.md").write_text(bad, encoding="utf-8")
    failed, _ = task.check(repo, baseline)
    (repo / "REVIEW.md").write_text(wrong, encoding="utf-8")
    wrong_failed, _ = task.check(repo, baseline)
    if not passed or failed or wrong_failed:
        ok = False
        print(f"CHECKER FAIL {task.id}: good={passed} bad_verdict={failed} "
              f"wrong_finding_or_blocker={wrong_failed} {detail[:400]}")
    (repo / "REVIEW.md").write_text(good, encoding="utf-8")
    victim = repo / sorted(scenario.expected_files)[0]
    original = victim.read_text(encoding="utf-8")
    victim.write_text(original + "\n# edited during review\n", encoding="utf-8")
    edited_passed, _ = task.check(repo, baseline)
    victim.write_text(original, encoding="utf-8")
    victim.unlink()
    deleted_passed, _ = task.check(repo, baseline)
    if edited_passed or deleted_passed:
        ok = False
        print(f"SCOPE FAIL {task.id}: edited_passed={edited_passed} deleted_passed={deleted_passed}")
shutil.rmtree(work, ignore_errors=True)
print(("PASS" if ok else "FAIL") + ": review checkers accept a correct review and reject wrong verdicts, findings, edits and deletions")

# Report: per-config grouping and --since filtering.
report_dir = Path(os.environ.get("MIDE_EVAL_WORK", "/tmp/opencode/mide-evals")) / "report-check"
report_dir.mkdir(parents=True, exist_ok=True)
results = report_dir / "results.jsonl"
def _row(ts, config, protocol, passed, task="review"):
    return {"schema": 1, "ts": ts, "config": config, "task": f"{task}-{config}-{protocol}",
            "run": 1, "suite": "review", "protocol": protocol, "scenario": task,
            "model": "m", "timeout_s": 900, "passed": passed, "detail": "",
            "wall_s": 10, "exit": 0, "timed_out": False, "session_id": "s",
            "duration_s": 10, "cost": 0.01, "tokens_input": 100, "tokens_output": 10,
            "tokens_reasoning": 0, "subagents": 1}
rows = [
    _row("2026-12-20T10:00:00+00:00", "current", "single", True, "time"),
    _row("2026-12-21T10:00:00+00:00", "current", "single", True),
    _row("2026-12-21T10:01:00+00:00", "current", "panel", False),
    _row("2026-12-21T10:02:00+00:00", "baseline", "single", False),
    _row("2026-12-21T10:03:00+00:00", "baseline", "panel", True),
]
results.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
sys.path.insert(0, str(ROOT / "evals"))
import run as eval_run  # noqa: E402
buf = io.StringIO()
with contextlib.redirect_stdout(buf):
    rc = eval_run.report(path=results, since="2026-12-21")
out = buf.getvalue()
report_ok = (
    rc == 0
    and "review protocol comparison" in out
    and "config=current" in out and "config=baseline" in out
    and "panel: 1/1 pass" in out and "single: 0/1 pass" in out
    and "panel: 0/1 pass" in out and "single: 1/1 pass" in out
    and "time" not in out
)
if not report_ok:
    ok = False
    print("REPORT FAIL\n" + out[-2000:])
shutil.rmtree(report_dir, ignore_errors=True)
print(("PASS" if ok else "FAIL") + ": review report groups by config and filters with --since")
sys.exit(0 if ok else 1)
