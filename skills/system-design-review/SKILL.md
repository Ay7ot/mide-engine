---
name: system-design-review
description: Review a system or change for the failure modes of system design components. Use when a change adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call, or a work order needs its system design block.
metadata:
  audience: lead, architect, builder, tester, reviewer, researcher
---
# System Design Review

## When to use
- A change adds, removes or changes a runtime component: service, worker, cron, queue, cache, database, search index, gateway, load balancer, rate limiter, external or internal dependency, public API or cross-service call.
- A project starts, or its load, latency, availability or dependency profile changes.
- A work order needs its system design block.
- A reviewer runs the system design pass.
- A design needs external evidence about a component's limits, quotas, SLA, failure modes, retention, cost, deprecation or exit plan.

## The rule
Every component is a trade. It removes one failure and introduces another. Do not add a component without naming the failure it removes, the failure it introduces, the signal that detects it, the owner, the rollback and the source. A component without a failure story is not designed.

## Component checklist
For each row, write `present`, `absent` or `n/a`. For a present component, fill the six output fields: failure removed, failure introduced, signal, owner, rollback and source. For an absent component, write why it is safe to omit and what limit would make it necessary.

| Component | It removes | It introduces | Ask |
|---|---|---|---|
| Monolith / service boundary | network calls between parts | one blast radius, one deploy cadence | What is the blast radius, and can I deploy this without the rest? |
| Microservices | code and deploy coupling | the network in the inner loop, partial failure | What is the synchronous call graph, and what happens when one node is down? |
| Load balancer | single-server failure | health-check failure, uneven load | What is the health signal, and what happens when it is wrong? |
| Health check | silent death | a false 200, cascading deep checks | Does it prove the process is alive or that it can serve? |
| API gateway | many entry points | one chokepoint, business logic creep | What happens when it is down, and what logic is allowed inside it? |
| Database / data store / search index | no durable state | the only stateful thing, the scaling limit | What is the write volume, growth, backup, restore and reindex time? |
| Sharding | one database's write ceiling | hot keys, cross-shard queries, resharding | What is the hottest key, and what happens at 10x? |
| Cache | latency | staleness, invalidation, stampede | How stale can it be, what invalidates it, and what happens on a miss storm? |
| Message queue | coupling and lost work | duplicates, ordering, lag, poison messages | Is delivery at-least-once, and is the consumer idempotent? |
| Retries | transient failure | retry storms, amplification, duplicate writes | What is the budget, the backoff, the jitter and the idempotency key? |
| Observability | blindness | dashboards without decisions | What alert fires before a customer calls? What is the SLO? |
| External dependency / third-party service | building and operating the capability yourself | someone else's failure domain, latency, quotas, cost, deprecation | What is the timeout, retry budget, fallback, quota, owner and exit plan? |
| Rate limiter | overload | blocking the wrong caller | Who is the caller, what is the quota, and what is the bypass? |
| On-call | nobody owns the failure | pager fatigue, hero dependency | Who gets paged, with what runbook, and what is the escalation? |

## Research inputs
The researcher can gather external facts in parallel with the internal design. Use primary sources and record the source and date.
- For every present external dependency, data store, search index, cache, queue, rate limiter or public API: limits, quotas, SLA, failure modes, retention, cost, deprecation, version and exit plan.
- If the evidence is missing, mark the row `research pending`, not `present`. A present row without a source for its external facts is a gap.
- Do not invent a vendor limit, quota, SLA or failure mode. The researcher supplies it.
- The lead reconciles the evidence into the work order before the plan. If the evidence changes the shape, update the architecture proposal.

## The architect check
The architect is not a component row. Before adding any row, answer its question: what is the actual load, and what complexity does it justify? A design for a billion users when there are twelve is the same failure as a cache with no invalidation. If the load does not justify the component, mark it absent and write the limit that would change the answer.

## Output
A table with: component, present/absent/n/a, failure removed, failure introduced, signal, owner, rollback, source. Then the top three risks and the decisions required. Every absent row gets a reason; a blank row is a gap. Every present external row has a source and date, or is marked `research pending`. Record the result in the work order system design block; update the project `architecture.md` when the baseline changes.

## Checklist
- [ ] Component table filled: present/absent/n/a, with a reason for every absent row
- [ ] Present components have failure removed, failure introduced, signal, owner and rollback
- [ ] External facts have a source and date, or the row is `research pending`
- [ ] The top three risks and the decisions required are written down
- [ ] The work order system design block is filled, or `n/a` with a reason

## Rules
- Separate fact from inference. State confidence.
- Prefer the smallest component set that meets the load and failure budget.
- A component that cannot be observed cannot be operated.
- A component that cannot be rolled back cannot be shipped.
- No unsourced external claim. The researcher supplies the evidence; the architect owns the decision.
- If a change adds, removes or changes a component without a system design row, stop and report.
