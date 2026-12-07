# ADR: System design gate for changes that add runtime components

- Status: Accepted
- Date: 2026-12-07
- Deciders: Operator (Ay7ot), Mide lead
- Builds on: `PRINCIPLES.md` sections 3 and 8, `docs/architecture.md`

## Context

Mide's build path is change-scoped. The work order is the contract, but it tracks surfaces, states, data, time, copy truth and money/concurrency. It has no rows for load, latency, cache, queue, sharding, retries, health, observability or rate limits. The architecture phase is optional and runs only for Complex work. The result: a change can pass the work order, tests and review while adding a cache without invalidation, a queue without idempotency, a retry without a budget, a health check that lies, or a dependency without a timeout.

The gap is not knowledge. Most engineers know these components. The gap is that the default build path never asks for the failure mode, the signal, the owner or the rollback.

## Decision

Add a system design gate to the workflow:

1. A canonical `system-design-review` skill with a 14-row table: 12 runtime and architecture components, plus the rate limiter and on-call. The architect is a separate meta-check, not a component row.
2. A system design block in the work order: scale, latency and availability, consistency, resilience, operations, and the component check.
3. A matching reviewer pass and tester risk rows.
4. An operational envelope in `/init-project` and the project architecture template.
5. Classification by blast radius: any change that adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call is Important at minimum, regardless of code size.
6. A pre-mortem in `/feature` before implementation.
7. Principle 13 in `PRINCIPLES.md`: system design before build.

## Alternatives

- **Add a single design doc and rely on the lead to read it.** Rejected: a doc is not a gate, so the default path would still skip it.
- **Add more rows to the work order only.** Rejected: the reviewer and tester would not check them, and the work order would grow without a shared checklist.
- **Extend `architecture-analysis` only.** Rejected: the reviewer and tester do not load that skill, and the architecture phase is still optional.
- **Create a separate review board.** Rejected: too much ceremony for a solo local tool. The gate should live in the existing work order and review gate.

## Consequences

- Triggered changes take longer: the lead must fill the system design block and the reviewer must check it.
- Small changes that add a dependency are no longer Simple or Moderate by default. Classification is by blast radius.
- The work order becomes longer, but every row can be `n/a` with a reason.
- The process remains local and deterministic. No runtime component is added.
- The new skill and rows must stay in sync with the architecture and review skills. Content tests in `tests/test_adapters.py` pin the text; they do not prove agent behavior.

## Verification

- Content pins in `tests/test_adapters.py` for the work order, lead routing, feature command, init-project, reviewer pass, tester rows, the 14-row component table and the 9-row reviewer coverage table. These prove text presence and composition, not agent behavior.
- Adapter render tests for OpenCode and Claude Code.
- Full test suite plus `bash -n scripts/mide`.

## Links

- `skills/system-design-review/SKILL.md`
- `skills/work-order/SKILL.md`
- `agents/lead.md`
- `agents/reviewer.md`
- `commands/feature.md`
- `commands/init-project.md`
- `PRINCIPLES.md`
