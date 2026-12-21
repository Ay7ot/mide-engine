# Panel review protocol and review eval

Date: 2026-12-21
Status: accepted, operator-requested 2026-12-21
Relates to: `2026-11-13-semantic-review-contract.md`,
`2026-12-14-external-review-findings-as-a-quality-metric.md`

## Context

The reviewer runs a fixed set of semantic passes in one context. That catches
the classes the brief names, but a single agent can anchor on its early
findings and skim a later pass; the external-review metric only notices the
miss after merge. The operator asked whether several independent agents looking
from different angles would catch more in one or two loops instead of several.

This is not a new kind of review. The existing `code-review` pass list already
names the angles. The question is whether independent contexts for each angle
improve recall enough to justify the extra agents and tokens.

## Decision

1. Add `panel-review`, a protocol that spawns four independent `reviewer`
   agents concurrently, each with one lens from the existing pass list:
   data-and-state, time-and-copy, money-concurrency-and-boundaries, and
   system-design-and-intent. The triggered `security` agent stays a gate, not a
   fifth lens.
2. Each lens returns findings (severity, location, concrete failure scenario),
   coverage for its passes, and a lens verdict. The lead synthesizes: merge
   duplicates, rank by severity, and aggregate. Any blocker from any lens or
   the security agent means CHANGES REQUESTED; a missing, failed or timed-out
   lens is a gap, not a pass. APPROVE requires all configured lenses and no
   blocker. The verdict stays pinned to the head SHA.
3. The panel is selectable (`/review panel`, or the `panel-review` skill) for
   Important or Complex changes. The single reviewer remains the default until
   the eval measures a better tradeoff.
4. Add an eval suite (`evals/review_tasks.py`, `--suite review`) with eight
   review scenarios: seven seeded defects across the lenses plus one clean
   change to measure false blockers. Each scenario runs once with a single
   reviewer and once with the panel, same model configuration, and writes
   `REVIEW.md`. Deterministic checks verify verdict, expected finding and that
   no source was edited.
5. Run the suite over a 2 to 3 day window (results append with UTC timestamps,
   `--report --since YYYY-MM-DD`). Switch the default to the panel only if the
   window shows a higher protocol pass rate (seeded-defect recall without
   clean-change false blockers) at an acceptable cost and wall-clock increase.

## Alternatives considered

- **Make the panel the default immediately.** Rejected. Five agents per review
  multiplies cost and latency, and the same model shares blind spots. Measure
  first.
- **Spawn five copies of the same full-checklist review.** Rejected. Without
  distinct lenses the copies correlate and mostly add duplicate nits and cost.
- **Replace the fixed checklist with panels.** Rejected. The semantic contract
  is the source of the angles; the panel only changes how they are run.
- **Let lens reviewers debate each other.** Deferred. Sequential debate adds
  latency and anchoring; independent parallel reads with lead synthesis is the
  smaller experiment. Revisit if the first numbers justify it.
- **No eval, trial on real PRs.** Rejected. Real PRs are noisy and slow to
  label; seeded scenarios give a deterministic recall and false-block signal.

## Consequences

- Important/Complex reviews can be run with four independent contexts and one
  synthesized verdict; Moderate stays single-reviewer.
- The tradeoff is measured before it becomes the default: pass rate, cost,
  wall clock and subagent count for each protocol per scenario.
- A `panel-review` review that loses a lens to a timeout or error cannot
  approve; that is visible as a gap rather than a silent pass.
- Eight scenarios is a small sample. The result is a direction, not a rate.
- The eval calls real models and is not part of CI; `tests/test_evals.py`
  guards the deterministic self-check and checker logic without a model.

## Validation

- `python3 evals/run.py --self-check` proves every check fails without work and
  every review fixture's tests pass.
- `python3 tests/test_evals.py` checks core and review task counts and exercises
  each review checker against a correct and a wrong synthetic `REVIEW.md`.
- Existing adapter and skill contract tests cover the new skill and prompts.
- The 2 to 3 day live run is the operator-run measurement; its numbers decide
  whether the single reviewer remains the default.

## Residual risk

- All lens agents share a model, so correlated misses remain; independent
  contexts reduce anchoring, not model blind spots.
- The seeded scenarios are short and self-contained; real diffs may be larger
  and may benefit less from a split.
- Reviewer false positives on clean changes are scored only as pass/fail, not
  counted per spurious finding.
- The panel's added cost and latency may outweigh the recall gain; that is the
  evaluation's question.
