---
name: work-order
description: Write a complete work order before delegating to a builder, tester or reviewer. Use when a task needs more than one step, when a subagent needs context, or when a change touches a user flow, data, time, money, permissions, a limit or a list that grows.
metadata:
  audience: lead, builder, tester, reviewer
---
# Work Order

## When to use
- Delegating implementation, testing or review to a subagent.
- Writing a plan task that someone else will execute.
- A change touches a user flow, a query, a status, a date, a count, a money path, a limit or a list that grows and the brief is still a sentence.
- A change adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call.

A work order is not a summary. It is the contract the builder implements and the reviewer checks. It is ready to build only when every row has a value or `n/a` with a reason, every triggered system design row has the failure it removes, the failure it introduces, the signal, the owner and the rollback, and every external row has a source and date. `research pending` is a draft-only state; a work order with a pending external row is not ready for the plan or the review.

## The contract
| Row | What to write |
|---|---|
| **Goal** | The user-visible outcome and the problem it solves. |
| **Non-goals** | What is deliberately out of scope. |
| **Surfaces** | Every screen, route, handler, component and entry point the change touches, and every other entry point that reaches it. |
| **States** | Every status, enum, access state and permission. For each: label, visibility, CTA, copy and gate. |
| **Optional fields** | Every combination of optional fields. Does a details control open when any field is present? |
| **Data** | Every value shown or sent: source field, unit, format, null/empty behavior, default, and whether a hardcoded value shadows real data. |
| **Cardinality** | Every join, group-by, dedupe and count. Can a one-to-many collapse? Does a total count every row? |
| **Time** | Every date comparison, date-only vs timestamp, local vs UTC, day/month boundary, DST, preset and clamp. |
| **Copy truth** | Every user-facing promise against the code path that actually runs. |
| **Money and concurrency** | Every event ordering, retry, double submit, webhook delay, partial failure and idempotency key. |
| **Limits** | Every bound the change enforces or inherits: length, count, size, page size, rate, timeout and concurrency. For each: the value, where it comes from, and what happens at the limit and one past it (accepted, clamped, truncated or rejected, with the message). If a value has no limit, say what an unbounded input does. |
| **Cost at 10x** | What one unit of work costs and where it breaks: queries (N+1), rows scanned, bytes over the wire, memory and CPU on the hot path, and the index or cache that keeps it fast. Name the volume where the cost stops being acceptable (10,000 rows, 100 concurrent requests) and which resource saturates first. `n/a` only when no query, loop, payload or render grows with the data. |
| **System design** | Every runtime component the change adds, removes or changes. Run the `system-design-review` component table. For each present component: failure removed, failure introduced, signal, owner, rollback and source. For every external row (external dependency, data store, search index, cache, queue, rate limiter or public API): a source and date. For each absent component: why it is safe to omit, and the limit that would make it necessary. |
| **Acceptance tests** | The behavioral test for each risky row. A source-pin test is not enough for logic, money, time, state or copy. |
| **Verification** | The exact commands for tests, typecheck, lint and build, plus what cannot run here. |
| **Review artifacts** | Pull request artifacts to publish to the PR's Artifacts tab (Markdown or self-contained HTML, name, commit association, owner of publication), or `n/a` with the reason. Use the `pr-artifacts` skill. |
| **Definition of done** | Every contract row proven or marked as a gap. The flow run end to end, or the gap stated. |

If a row does not apply, write `n/a` and the reason. Do not leave it blank.

## System design block
For a triggered change, fill the block even when the feature is small:
- **Scale:** expected load, growth, data volume, read/write ratio.
- **Latency and availability:** budget, timeouts, rate limits.
- **Consistency:** cache and invalidation, queue and ordering, idempotency, transaction boundary.
- **Resilience:** retries, backoff, retry budget, circuit breaker, partial failure, fallback.
- **Operations:** health and readiness, observability signals, rollback.
- **Component check:** the `system-design-review` table, with present/absent/n/a and the reason.
- **Top risks:** the top three failure risks and the decisions required.
- **Research:** research ids or sources for the external component facts; `n/a` if none. Draft rows may be `research pending`; they must resolve before the plan.

## Template
```
Goal:
Non-goals:
Surfaces:
States:
Optional fields:
Data:
Cardinality:
Time:
Copy:
Money/concurrency:
Limits:
Cost at 10x:
System design:
  Scale:
  Latency/availability:
  Consistency:
  Resilience:
  Operations:
  Component check:
  Top risks:
  Research:
Acceptance tests:
Verification:
Review artifacts:
Definition of done:
Stop conditions:
```

## Stop conditions
The builder infers implementation details from the repo, docs and tests. It returns one question only when a product, architecture, scope or security decision is genuinely missing and would change the outcome. A missing test command or a naming choice is not a stop condition.

## Delegation notes
- One writer per worktree. Name the worktree and the branch.
- Give the builder the base SHA and the diff base.
- Give the reviewer the head SHA, the work order, the pre-flight output, the raw verification output, and any `TESTING.md` test map and visual QA report when present.
- Give the tester the risk matrix and the environment constraints.
- If the work order changes after work starts, record the change and re-review the delta.

## Checklist
- [ ] Goal, non-goals and user-visible outcome
- [ ] Surfaces and every entry point
- [ ] State matrix, optional-field matrix, data map, cardinality, time and copy truth
- [ ] Money and concurrency rows, or `n/a`
- [ ] Limits row: every enforced or inherited bound with its value and rejection path, or `n/a`
- [ ] Cost at 10x row: the volume where it breaks and the resource that saturates, or `n/a`
- [ ] System design block, or `n/a` with the reason (trigger: adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call)
- [ ] Component check: present rows have failure removed, failure introduced, signal, owner, rollback and source; absent rows have a reason
- [ ] Draft external rows are `research pending` only while the researcher is working
- [ ] At plan and review time, every external row has a source and date; no `research pending` remains
- [ ] Top three risks and the decisions required are written down
- [ ] Behavioral acceptance test per risky row
- [ ] Verification commands and definition of done
- [ ] Review artifacts row: publication target, format, name and commit association, or `n/a` with the reason
- [ ] Stop conditions limited to real decisions
- [ ] Worktree, branch and base SHA named
