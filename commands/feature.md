---
description: "Run the full Mide feature workflow"
targets:
  opencode:
    agent: lead
    subtask: false
---
Run the Mide feature workflow. Request: $ARGUMENTS

## Steps
1. Read `~/Mide/PRINCIPLES.md`, `~/Mide/data/USER.md`, and the project `AGENTS.md` if present.
2. **Understand the request.** Clarify only genuine ambiguities (one question max); otherwise proceed.
3. **Explore the project** with the explorer agent if unfamiliar or unmapped: map stack, structure, relevant files, conventions, tests, integration points.
4. **Search Mide**: use `mide-memory` MCP (`get_project_context`, `search_knowledge`, `search_research`, `search_decisions`) for prior context, decisions, and research on this feature area.
5. **Research unfamiliar technology** with the researcher agent when it needs external sources (primary sources; persist via `record_research` if reusable). Otherwise use websearch/webfetch directly.
6. **Produce architecture proposal** when the change is non-trivial or touches a system design trigger (adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call), using the `architecture-analysis` skill. Delegate to the architect agent only for complex or novel design. Cover: problem, current system, requirements, proposed architecture, alternatives, tradeoffs, failure modes, system design components, security/scalability/observability, testing strategy, recommendation, human decisions required.
   - Run the `system-design-review` pre-mortem. Record the component table and the top three risks in the work order: present/absent, failure removed, failure introduced, signal, owner and rollback. If a triggered change has no failure story, stop and report.
7. **Ask only necessary human questions.** For significant architecture, present the proposal and require approval per the human approval gate.
8. **Wait for approval** when required (major architecture, destructive migrations, production deploy, security-sensitive, irreversible, significant infra, major product behavior, substantial cost).
9. **Write the implementation plan** (lead, `project-planning` skill): phases, tasks, dependencies, acceptance criteria, testing/migration/documentation requirements; register tasks via `record_task`. Each task uses the `work-order` skill's contract: surfaces, states, optional fields, data, cardinality, time, copy truth, money/concurrency, system design, acceptance tests, verification and definition of done.
10. **Implement** directly, or delegate to builder agent(s) for large or parallel work. Give every builder a complete work order, not a summary. A work order is complete only when every row has a value or `n/a` with a reason, and the system design block is filled for a triggered change. Use `mide worktree new` per builder task for isolated git worktrees; never two writers in one tree.
11. **Run verification**: builder runs tests inline for Moderate work; use the tester agent for Important, Complex, and every Moderate change at the review gate. Run tests, typecheck, lint, and a clean build; capture raw output. Do not report PASS without fresh command output. For an external contributor's change, run verification in a disposable environment.
12. **Run the review gate per mergeable change** with the reviewer agent and the review packet: the head SHA, diff and changed files, work order and acceptance criteria, the system design block, raw verification output, CI status, project rules, and sensitive-path flags. Mandatory for every non-trivial change and every sensitive path. The reviewer runs the system design pass for every triggered change. Review the exact head SHA; if commits land after the review, re-review the delta. One branch-level review does not cover PRs created later. Run security review for auth, payments, PII or PHI, data or migrations, concurrency, build config, public APIs, dependencies, secrets, infrastructure, or deployment. The reviewer may run its allowlisted verification commands; if a command is not allowed, have the tester run it and pass the raw output. For an external or untrusted change, do not ask the reviewer to execute test or build code; use the tester or CI output. After the PR opens, resolve every Vercel review thread. Do not merge with an unresolved blocker or an unresolved Vercel finding.
13. **Update project knowledge**: `update_project_state`, `record_task` statuses, `record_decision` for significant decisions, `record_research` for reusable findings. Record the reviewed head SHA and the Vercel thread count.
14. **Produce a final report**: what was done, key decisions, verification evidence, the reviewed head SHA, outstanding risks, and the next decision. If a decision genuinely remains, use the `question` tool; otherwise stop after the report.

## Discipline
- Choose the simplest workflow that safely accomplishes the task. Do NOT invoke every agent for every feature.
- Simple changes: docs-only, typo, comment, formatting, or a one-line obvious fix with no behavior change and no runtime component or dependency change; implement directly with verification, and review only if sensitive. Moderate: implement (lead or builder) with tests inline, then tester -> reviewer. Important: explorer (if unmapped) -> builder -> tester -> reviewer. Complex: full pipeline above.
- System design trigger: any change that adds, removes or changes a runtime component, external or internal dependency, cache, queue, background job, data store, public API or cross-service call is Important at minimum, regardless of code size. It runs the system design pre-mortem before the plan.
- The review gate is not optional for non-trivial work. The Simple exemption set is the only no-review bucket; if unsure, review.
- Do not modify code based on first impressions. Map before modifying.
- If implementation reveals an architectural problem, stop and report instead of silently redesigning.