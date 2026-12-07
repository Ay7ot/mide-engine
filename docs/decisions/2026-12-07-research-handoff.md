# ADR: Research handoff for the system design gate

- Status: Accepted
- Date: 2026-12-07
- Deciders: Operator (Ay7ot), Mide lead
- Builds on: `skills/system-design-review/SKILL.md`, `docs/decisions/2026-12-07-system-design-gate.md`

## Context

The system design gate requires every present component to name the failure it
removes, the failure it introduces, the signal, the owner and the rollback. It
did not require evidence for the external facts those rows depend on: vendor
limits, quotas, SLAs, failure modes, retention, cost, deprecation and exit plans.
The researcher existed but was not wired into the gate, and `/feature` ran
research before architecture and system design, not in parallel. An external
dependency row could therefore be filled from memory or guesswork and still pass
the work order, the reviewer and the merge gate.

## Decision

1. The `system-design-review` skill includes the researcher in its audience and
   adds a Research inputs section. External rows may be `research pending` only
   while the researcher is working; they need a source and date before the plan
   and review. The `/init-project` baseline may start with `research pending`
   rows; resolve them before the first triggered build.
2. The researcher loads `system-design-review` when the task is a system design
   review and returns a component evidence table: component, question, finding,
   source, date and confidence. Findings are persisted with `record_research`.
3. The `technical-research` skill covers component limits, quotas, SLA, failure
   modes, retention, cost and deprecation, and outputs a component evidence table.
4. `/feature` starts the researcher on the external facts in parallel with the
   internal design. The lead starts the system design table and marks external
   rows `research pending`, then reconciles the evidence before the plan.
5. The work order gets a Research field with the research ids or sources, and the
   component check includes a source per present external row.
6. The reviewer checks that every external row has a source and date; a
   `research pending` row at review time is a blocker.

## Alternatives

- **Research first, design second.** Rejected: it serializes two independent
  questions and delays the internal design for facts that usually do not change
  the shape.
- **Let the architect do the research.** Rejected: it loses the researcher's
  primary-source discipline, freshness rules and cross-checking.
- **No source requirement.** Rejected: the gate would still accept guessed vendor
  limits and SLAs.
- **Run research through the general web tools only.** Rejected: the researcher
  already has the source order, persistence and secret-handling rules.

## Consequences

- A triggered change takes slightly more coordination: the lead must split the
  design question from the external-facts questions and reconcile two streams.
- The researcher is read-only and the architect is markdown-only, so they can run
  in parallel with separate write scopes.
- A `research pending` row is a visible draft state that blocks the plan and the
  review. A present row without a source is a gap.
- The work order and project architecture template grow by one Research field and
  one Source column.
- The process remains local and deterministic. No runtime component is added.

## Verification

- Content pins in `tests/test_adapters.py` for the research inputs, the
  researcher's skill reference, the feature command's parallel instruction, the
  work order Research field and the reviewer's source check.
- Adapter render tests for OpenCode and Claude Code.
- Full test suite plus `bash -n scripts/mide`.

## Links

- `skills/system-design-review/SKILL.md`
- `skills/technical-research/SKILL.md`
- `agents/researcher.md`
- `commands/feature.md`
- `agents/lead.md`
- `skills/work-order/SKILL.md`
- `agents/reviewer.md`
- `skills/code-review/SKILL.md`
- `skills/testing/SKILL.md`
- `skills/architecture-analysis/SKILL.md`
- `commands/research.md`
