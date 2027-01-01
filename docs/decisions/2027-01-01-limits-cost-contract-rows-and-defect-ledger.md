# Limits and cost rows in the review contract, and a defect ledger

Date: 2027-01-01
Status: accepted
Relates to: `2026-11-06-mandatory-review-gate-and-reviewer-verification.md`,
`2026-11-13-semantic-review-contract.md`,
`2026-12-14-external-review-findings-as-a-quality-metric.md`

## Context

The semantic contract works for the classes it covers. After it landed on
2026-11-14, five PRs merged with zero external findings, and the review eval on
2026-12-23 found every seeded defect in all eight scenarios (single reviewer
8/8, panel 7/8 with a false blocker on the clean scenario).

Two defect classes the operator named are not in the contract at all: input
limits and the cost or carrying load of a change.

- The work order has rows for state, optional fields, data, cardinality, time,
  copy truth, money/concurrency and system design. No row asks for the value of
  a bound, what happens one past it, or what a unit of work costs at volume.
- The review's semantic passes mirror those rows, so a reviewer who checks the
  table never checks limits or cost unless the change triggers the system
  design block (a new runtime component, dependency, cache, queue, store, API
  or cross-service call). A plain handler that reads the whole table is in
  neither.
- The scale baseline is asked for and never written. `/init-project` step 7
  requires an operational envelope in `projects/<name>/architecture.md`, and
  `templates/project/architecture.md` carries the section, but none of the 23
  existing project `architecture.md` files has a load, latency or scale
  section.
- A real production example: the realtime bus recorded 202,845 rows in 7 days,
  99.88% of it read-receipt and badge churn against 322 real messages
  (research 2026-10-05, project TRIMFITT). No row in the contract would have
  caught that fan-out at design or review time.
- The one feedback loop that grew the contract from evidence (a real finding
  becomes a row and a test) only runs for external PR findings. Production bugs
  are fixed and forgotten.

## Decision

1. Add two rows to the `work-order` contract and its wiring prompts (lead,
   builder, tester, feature command, project planning): **Limits** (every
   enforced or inherited bound: value, source, and the behavior at the limit and
   one past it, with the rejection path) and **Cost at 10x** (queries, rows,
   bytes, memory and CPU per unit of work, the volume where the cost stops being
   acceptable, and the resource that saturates first). Both may be `n/a` with a
   reason.
2. Add one combined semantic pass, **Limits and cost**, to the `code-review`
   and reviewer semantic tables and the reviewer coverage table, owned by the
   money, concurrency and boundaries lens in `panel-review` so the four-lens
   assignment still covers every pass exactly once. The semantic tables and
   coverage tables go from nine to ten passes.
3. Each new pass ships with a seeded eval scenario, as the 2026-12-14 ADR
   requires for a contract change: `review-*-limits` (a 5 MB upload cap promised
   in the docstring with the defined `MAX_BYTES` never checked) and
   `review-*-cost` (a per-customer lookup that reads every order and filters in
   memory). The review suite goes from 16 to 20 tasks.
4. Add a **defect ledger**, `knowledge/engineering/defect-ledger.md` in the
   Mide data directory, defined in the `debugging` skill and the `/debug`
   command. Every bug that reaches a user, production or an external reader
   gets a row: date, project, class (the contract row that should have caught
   it, or `no row`), summary, found by, and why it escaped plus what changed. A
   class with a row is a gap in the row's width, the reviewer's coverage or the
   tests; a class without a row is a proposal for a row and an eval scenario.
   The metric is escaped defects per project per month by class.

## Alternatives considered

- **A dedicated performance and scale skill.** Deferred, not rejected. The
  missing thing at review time is a row the reviewer must answer, not more
  procedure. A skill is the right home once the audits produce repeatable
  method; adding it first would be prose with no gate entry.
- **A capacity sheet and load audit first.** Rejected for this change, kept as
  the next step. Scale is a property of the shipped system shape, so the audit
  is how already-shipped platforms get fixed. It needs real numbers per
  project and is not a one-file engine change.
- **Widen the system design block instead of adding rows.** Rejected. The block
  only triggers on a runtime component, so it would still miss a handler that
  reads an unbounded table.
- **Add the rows without eval scenarios.** Rejected. Untested contract prose is
  how the operational envelope ended up in `/init-project` and in no project.
  The 2026-12-14 ADR already requires a scenario per external finding; the same
  rule applies to a row.
- **A separate ledger per project instead of one cross-project ledger.** The
  per-project state entry stays (the root cause and fix); the ledger is the
  cross-project classification that the engine grows from, so one file.

## Consequences

- A change that adds an unenforced limit or an unbounded query is now a
  contract gap and a review finding, not a production surprise.
- The coverage table has ten rows in both single and panel protocols. The
  panel test now guards exactly-once assignment of ten passes.
- The review eval is 20 tasks; the exit criteria for the new rows are the two
  seeded scenarios, not prose.
- Every production defect produces a row and a classification, so the "fewer
  bugs in production" claim becomes a counted number instead of an impression.
- Nothing here fills the operational envelope for existing projects; the
  capacity audit remains open.

## Validation

- `python3 tests/test_adapters.py`: 10 semantic passes in code-review, reviewer
  and panel lens table; new work-order rows, template rows, lead/builder/tester
  and feature command wiring; debugging skill and debug command carry the
  ledger.
- `python3 tests/test_evals.py`: 20 review tasks; self-check fails on every
  untouched fixture including `limits` and `cost`; fixture tests pass. The
  discrimination assertions check sample correct phrasings for both new
  scenarios and sample unrelated findings on the same path; they are heuristic,
  not proof that the keyword matcher has no collision.
- Full suite per `TESTING.md`.

## Residual risk

- A reviewer told to check limits can still anchor on the story in the diff and
  miss a bound inherited from a caller or a database. The row raises recall; it
  does not prove absence.
- The cost row depends on knowing the volume. Without a project load envelope
  the reviewer estimates. The row asks for the estimate and the resource, not a
  benchmark.
- The ledger is only as good as the habit of recording. Nothing enforces it
  until the `/merge` or project-state path reads it.
- The two new eval scenarios pass only when the reviewer finds one seeded
  defect each; they do not prove the pass catches all limit or cost defects.
