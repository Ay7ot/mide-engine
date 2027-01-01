---
name: project-planning
description: Turn approved architecture into small, verifiable implementation tasks with dependencies and acceptance criteria. Use before delegating implementation.
metadata:
  audience: lead
---
# Project Planning

## When to use
- Breaking an approved architecture/feature into implementable work.
- Decomposing a large change for parallel execution.

## Rules
- Tasks small enough for independent implementation and verification when practical.
- Each task uses the `work-order` skill's contract: goal, non-goals, surfaces, states, optional fields, data, cardinality, time, copy truth, money/concurrency, limits, cost at 10x, system design, acceptance tests, verification and definition of done.
- A task that adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call carries the system design block. De-risk the failure path early.
- Explicit dependencies between tasks; no silent coupling.
- Acceptance criteria per task, verifiable deterministically (tests, typecheck, lint, build).
- Phases ordered by dependency and risk; de-risk early (build the risky/thin slice first).
- Identify parallelizable tasks; specify each worktree with `mide worktree new` (branch/worktree naming stays as-is) for the lead or builder to create, and track explicit ownership/branch/worktree/dependencies/merge state. This skill grants no shell access; if your agent cannot run bash, put the exact commands in the plan.
- Register tasks on the blackboard (`mide-memory` `record_task`) with owner + status.
- Keep IN/OUT of scope explicit.

## Output: implementation plan
- **Phases** (ordered, each with a goal)
- **Tasks** (id, title, description, dependencies, acceptance criteria)
- **Testing requirements**
- **Migration requirements** (if applicable)
- **Documentation requirements**
- **Parallelization** (worktree/ownership per task)

## Task sketch
- id: T-3
- title: Add idempotency key handling to charge creation
- depends_on: T-2 (charge endpoint scaffold)
- acceptance: POST with duplicate key returns existing charge, no double charge; covered by unit test
- worktree: feat-billing-charges (builder-alpha)

## Checklist
- [ ] Phases with goals
- [ ] Tasks small + independently verifiable
- [ ] Dependencies explicit
- [ ] System design block on triggered tasks, or `n/a` with the reason
- [ ] Acceptance criteria deterministic
- [ ] Parallelization/worktree plan
- [ ] Registered on blackboard
