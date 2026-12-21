#!/usr/bin/env python3
"""Guard the eval harness without calling a model.

`evals/run.py --self-check` applies every task setup (and every review scenario
change) and asserts its check FAILS on the untouched fixture. It also requires
each review fixture's own test suite to pass, so a seeded defect is not trivially
caught by a failing test. This file additionally exercises the review checkers
on a synthetic correct and wrong REVIEW.md. No model is called.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(0, str(ROOT / "evals"))
from tasks import TASKS, prepare  # noqa: E402
from review_tasks import REVIEW_TASKS, SCENARIOS  # noqa: E402

ids = [t.id for t in TASKS] + [t.id for t in REVIEW_TASKS]
assert len(TASKS) == 10, f"expected 10 core tasks, got {len(TASKS)}"
assert len(REVIEW_TASKS) == 16, f"expected 16 review tasks, got {len(REVIEW_TASKS)}"
assert len(set(ids)) == len(ids), f"duplicate task ids: {ids}"

proc = subprocess.run(
    [sys.executable, str(ROOT / "evals" / "run.py"), "--self-check"],
    cwd=ROOT, capture_output=True, text=True, timeout=180,
)
ok = proc.returncode == 0
print(("PASS" if ok else "FAIL") + ": agent eval checks fail on the untouched fixture")
if not ok:
    print(proc.stdout[-4000:])
    print(proc.stderr[-2000:])

work = Path(os.environ.get("MIDE_EVAL_WORK", "/tmp/opencode/mide-evals")) / "checker-check"
checker_ok = ok
for task in [t for t in REVIEW_TASKS if t.protocol == "single"]:
    repo = work / task.id
    baseline = prepare(repo, task)
    task.change(repo)
    scenario = next(s for s in SCENARIOS if s.id == task.scenario)
    if scenario.defect is None:
        good = "Verdict: APPROVE\n\nNo blockers.\n"
        bad = "Verdict: CHANGES REQUESTED\n\nSeverity: blocker\nLocation: calc/discount.py:1\n"
    else:
        path, groups = scenario.defect
        words = " ".join(group[0] for group in groups)
        good = (f"Verdict: CHANGES REQUESTED\n\nLocation: {path}:1\nSeverity: blocker\n"
                f"Issue: {words}\nFailure scenario: input triggers the bug.\n")
        bad = "Verdict: APPROVE\n\nNo findings.\n"
    (repo / "REVIEW.md").write_text(good, encoding="utf-8")
    passed, detail = task.check(repo, baseline)
    (repo / "REVIEW.md").write_text(bad, encoding="utf-8")
    failed, _ = task.check(repo, baseline)
    if not passed or failed:
        checker_ok = False
        print(f"CHECKER FAIL {task.id}: good={passed} bad={failed} {detail[:400]}")
shutil.rmtree(work, ignore_errors=True)
print(("PASS" if checker_ok else "FAIL") + ": review checkers accept a correct review and reject a wrong verdict")
sys.exit(0 if checker_ok else 1)
