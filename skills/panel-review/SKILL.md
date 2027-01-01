---
name: panel-review
description: "Run an independent multi-lens review panel: spawn parallel reviewer agents, each with one pass lens from code-review, then synthesize deduplicated findings and one head-pinned verdict. Use when reviewing an Important or Complex change or evaluating review coverage."
---
# Panel Review

## When to use
- Reviewing an Important or Complex change where one reviewer's pass list may miss a defect class.
- Comparing single-reviewer and panel coverage (the `evals/` review suite).
- Not for Simple changes or routine Moderate changes: one reviewer with `code-review` is the default.

## Packet and scope
Same packet as `code-review`:
1. Pin the head SHA. The verdict covers that SHA only; if a commit lands after the review, re-review the delta.
2. Build the packet: exact diff and changed files, the diff pre-flight output, plan and acceptance criteria, the system design block and research evidence, project rules, sensitive-path flags, raw verification output, any `TESTING.md` test map and visual QA report, and PR artifact names, numbers, types and commit OIDs.
3. Give every lens the same packet, working directory, base and head SHA, and the read-only verification commands it may run.
4. Nothing is fixed during review.

## Lenses
Spawn one `reviewer` subagent per lens in parallel. Each agent runs only its lens's passes from `code-review` (plus `system-design-review` for the system design lens), writes a concrete failure scenario for every finding, and returns a coverage table for its slice.

| Lens | Passes | Look for |
|---|---|---|
| **Data and state** | Surface inventory, Data provenance, State matrix, Optional-field render, Cardinality | Missed entry point, wrong field or hardcoded value shadowing data, a status or label or gate that lies, a details control that fails to open, a join or count that collapses a one-to-many |
| **Time and copy** | Time, Copy truth, Removed behaviour, Compatibility | Day/month/DST/UTC boundary, local vs UTC, promised behavior the code path does not implement, deleted guard or error path, broken external consumer or stored format |
| **Money, concurrency and boundaries** | Money and concurrency, Limits and cost, Data and concurrency, Cross-boundary pass, Callers and callees, Failure handling, Security | Retry without idempotency, double submit, partial failure, unbounded list, limit with no rejection path, page size with no cap, N+1 query, cost at 10,000 rows, DB type vs parameter, timestamp precision, serialization, concurrency token, broken caller contract, deleted guard or error path, authN/Z, input validation, injection, SSRF, IDOR, webhooks, sensitive log data |
| **System design and intent** | System design, Intent, Project rules, Weight, Root cause vs patch, Duplication, Line by line, Tests | Component without the failure it removes, the failure it introduces, signal, owner or rollback; unsourced or `research pending` external row; cache without invalidation; queue without idempotency; retry without a budget; drift from the approved plan or architecture; rule violation, redundant abstraction, line-level bug, missing meaningful test |

The lens table is the authoritative pass assignment: each lens runs only its listed passes. If a lens notices a cross-cutting concern outside its column, it may note it, but it does not claim that pass as covered. Every mandatory semantic pass (Surface inventory, Data provenance, State matrix, Optional-field render, Cardinality, Time, Copy truth, Money and concurrency, Limits and cost, System design) and every `code-review` general pass (Intent, Line by line, Removed behaviour, Callers and callees, Security, Data and concurrency, Compatibility, Failure handling, Duplication, Weight, Root cause vs patch, Project rules, Tests) is owned by exactly one lens; the cross-boundary pass belongs to the money, concurrency and boundaries lens.

When the change touches auth, payments, PII or PHI, data or migrations, concurrency, build config, public APIs, dependencies, secrets, infrastructure or deployment, also invoke the `security` agent. It is a gate, not a fifth lens; its findings join the synthesis. The security agent clears only with `Verdict: SAFE`; `Verdict: ISSUES FOUND` or any critical or high finding blocks. The Security pass in the money lens does not replace the security agent when a trigger applies.

## Dispatch
All lens reviewers run concurrently, each with its own context. Do not share one lens's findings with another before they report.
- Each lens returns findings with severity (blocker / major / minor / nit), location (path:line), issue, concrete failure scenario, suggested fix; coverage rows for its passes (`yes` with count or `n/a` with reason); and a lens verdict (APPROVE / CHANGES REQUESTED).
- A lens that fails, times out or returns no coverage is a gap, not a pass. It blocks approval: re-run it or issue CHANGES REQUESTED naming the missing lens. Do not record "conditional" as a verdict; the only verdicts are APPROVE and CHANGES REQUESTED.
- Security findings join the same synthesis; security clears only with `Verdict: SAFE`, and `ISSUES FOUND` or any critical or high finding blocks.

## Synthesis
- Merge duplicates (same defect, same place, same reason). Keep findings that state a concrete failure scenario; label unconfirmed ones as inference.
- Rank by severity: correctness and security first, then data, then cleanup.
- **Verdict:** any lens verdict CHANGES REQUESTED or any blocker from any lens means CHANGES REQUESTED. APPROVE requires every configured lens to have reported APPROVE, the security agent to have cleared with `Verdict: SAFE` when triggered, and no unresolved blocker or critical/high security finding. A missing, failed or timed-out lens, or a `research pending` external row, blocks approval; issue CHANGES REQUESTED naming the gap.
- The verdict is for the pinned head SHA. Name that SHA in the output.
- The lead owns the synthesized verdict. Reviewers never edit source and never fix findings.

## Output
Start with the head SHA, then:
1. The merged coverage table (all ten mandatory semantic passes, with the lens that ran each).
2. Findings, severity-ranked, each tagged with its lens.
3. Lens verdicts and any disagreements.
4. **Verdict**: APPROVE or CHANGES REQUESTED, the blockers, the head SHA covered, and any scope or lens that could not be reviewed.

## Checklist
- [ ] Head SHA pinned; exact diff and packet built before dispatch
- [ ] Four lens reviewers spawned concurrently with the same packet and separate contexts
- [ ] Security agent invoked when a sensitive path is touched; only `Verdict: SAFE` clears it
- [ ] Every lens returned findings and coverage for its passes; a missing lens blocks approval and is named
- [ ] Duplicates merged, findings ranked, every blocker has a concrete failure scenario
- [ ] Every mandatory semantic pass and every `code-review` general pass is assigned to one lens; the cross-boundary pass belongs to the money, concurrency and boundaries lens
- [ ] Any lens verdict CHANGES REQUESTED or blocker means CHANGES REQUESTED; APPROVE requires all lenses and security clearance
- [ ] Verdict pinned to the head SHA; no source edits during review; no finding silently fixed
