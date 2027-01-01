---
name: debugging
description: Systematic bug investigation. Investigate, reproduce, and test hypotheses before modifying code. Use when diagnosing a reported problem.
metadata:
  audience: lead, builder, tester
---
# Debugging

## When to use
- A reported bug, error, or incident.
- Unexplained behavior in a feature.

## Procedure
1. **Investigate logs.** Find logs for the problem window. Use observability (dashboards, error trackers) if available. Correlate timestamps.
2. **Inspect relevant code.** Map the code path (entry point -> failing point). Read the actual implementation, not assumptions.
3. **Search recent changes.** `git log`, `git diff` for commits that could have introduced the regression.
4. **Reproduce where possible.** Write a test or run a controlled command that reproduces. If not reproducible, document the evidence gap.
5. **Identify hypotheses.** Rank plausible root causes by likelihood, each tied to evidence.
6. **Test hypotheses.** Support/refute with logs, tests, targeted experiments BEFORE changing code.
7. **Implement the fix.** Smallest correct change; follow conventions.
8. **Add regression test.** A test that would have failed before the fix.
9. **Classify the defect and record it in the defect ledger.** See below.
10. **Verify.** Run tests, typecheck, lint, build. Confirm reproduction no longer fails.
11. **Report.** Root cause (with evidence), fix, verification evidence, regression coverage, and the defect class and ledger action.

## Defect ledger
Every bug that reaches a user, production or an external reader is recorded in
`knowledge/engineering/defect-ledger.md` in the Mide data directory. The ledger
is the feedback loop that grows the review contract from real defects instead of
guesses. If the file does not exist, create it with this header and separator,
then append one row per defect in the same turn as the fix:

```
| date (UTC) | project | class | summary | found by | escape and action |
|---|---|---|---|---|---|
```

- **class** is the contract row that should have caught it: `surfaces`, `data`,
  `state`, `cardinality`, `time`, `copy`, `optional-field`, `money/concurrency`,
  `limits`, `cost`, `system-design`, or `no row` when no row exists yet.
- **found by**: review gate, test, CI, production, external reader.
- **escape and action**: why it escaped (the missing or too-narrow row, the
  untested boundary, the static check that was absent) and what changed as a
  result: a contract row, a regression test, an eval scenario, or nothing with
  the reason.
- A class that already has a row is a gap in the row's width, the reviewer's
  coverage or the tests. A class with no row is a proposal for a new row plus a
  seeded eval scenario. Do not add a row to the engine without a real defect
  behind it, or an operator-requested class with a seeded eval scenario.
- The metric is escaped defects per project per month by class. Count the ledger
  rows by class when reporting; do not estimate.

## Discipline
- Do NOT patch based on the first hypothesis. Investigate first.
- If blocked (no logs, can't reproduce), say so and propose the most likely cause with supporting evidence — do not guess a fix.
- One fix per confirmed cause. Don't pile on speculative fixes.

## Checklist
- [ ] Logs investigated
- [ ] Code path mapped
- [ ] Recent changes searched
- [ ] Reproduction attempted (or gap documented)
- [ ] Hypotheses tested before coding
- [ ] Regression test added
- [ ] Defect classified and recorded in `knowledge/engineering/defect-ledger.md`
- [ ] Verified with deterministic tooling