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
| **Data and state** | Data provenance, state matrix, optional-field render | Wrong field or hardcoded value shadowing data, a status or label or gate that lies, a details control that fails to open |
| **Time and copy** | Time, copy truth, removed behaviour, compatibility | Day/month/DST/UTC boundary, local vs UTC, promised behavior the code path does not implement, deleted guard or error path |
| **Money, concurrency and boundaries** | Money and concurrency, cross-boundary pass, callers and callees, failure handling | Retry without idempotency, double submit, partial failure, DB type vs parameter, timestamp precision, serialization, concurrency token, broken caller contract |
| **System design and intent** | System design, intent, project rules, weight and root cause | Component without the failure it removes, the failure it introduces, signal, owner or rollback; unsourced or `research pending` external row; cache without invalidation; queue without idempotency; retry without a budget; drift from the approved plan or architecture |

When the change touches auth, payments, PII or PHI, data or migrations, concurrency, build config, public APIs, dependencies, secrets, infrastructure or deployment, also invoke the `security` agent. It is a gate, not a fifth lens; its findings join the synthesis.

## Dispatch
- Spawn the four lens reviewers concurrently, one task per lens, each with its own context. Do not share one lens's findings with another before they report.
- Each lens returns findings with severity (blocker / major / minor / nit), location (path:line), issue, concrete failure scenario, suggested fix; coverage rows for its passes (`yes` with count or `n/a` with reason); and a lens verdict (APPROVE / CHANGES REQUESTED).
- A lens that fails, times out or returns no coverage is a gap, not a pass. Re-run it or record the review as conditional.
- Security findings join the same synthesis.

## Synthesis
- Merge duplicates (same defect, same place, same reason). Keep findings that state a concrete failure scenario; label unconfirmed ones as inference.
- Rank by severity: correctness and security first, then data, then cleanup.
- **Verdict:** any blocker from any lens or the security agent means CHANGES REQUESTED. APPROVE requires every configured lens to have reported, the security agent to have cleared when triggered, and no unresolved blocker. A missing lens or a `research pending` external row blocks approval.
- The verdict is for the pinned head SHA. Name that SHA in the output.
- The lead owns the synthesized verdict. Reviewers never edit source and never fix findings.

## Output
Start with the head SHA, then:
1. The merged coverage table (all nine passes, with the lens that ran each).
2. Findings, severity-ranked, each tagged with its lens.
3. Lens verdicts and any disagreements.
4. **Verdict**: APPROVE or CHANGES REQUESTED, the blockers, the head SHA covered, and any scope or lens that could not be reviewed.

## Checklist
- [ ] Head SHA pinned; exact diff and packet built before dispatch
- [ ] Four lens reviewers spawned concurrently with the same packet and separate contexts
- [ ] Security agent invoked when a sensitive path is touched
- [ ] Every lens returned findings and coverage for its passes; missing lens recorded as a gap
- [ ] Duplicates merged, findings ranked, every blocker has a concrete failure scenario
- [ ] Verdict pinned to the head SHA; APPROVE requires all lenses and no blocker
- [ ] No source edits during review; no finding silently fixed
