---
name: testing
description: Write meaningful tests and verify changes with deterministic tooling, up to running the real app to see the change work. Use when creating tests, running the suite, verifying acceptance criteria, or confirming a change works end to end.
metadata:
  audience: tester, builder
---
# Testing

## When to use
- Adding coverage for new behavior.
- Verifying a change or a fix (regression tests).
- Signing off acceptance criteria.

## Rules
- Prefer deterministic tools: test runner, typecheck, lint, build, static analysis. LLM judgment is secondary evidence.
- Test behavior, not implementation. Assert on observable outcomes.
- Cover the risky paths: boundaries, empty input, invalid input, failure injection, concurrency, idempotency, timezones, unicode.
- For a limit, test at the limit and one past it. For cost, seed realistic volume (thousands of rows, not 3) and assert the query count, the row bound or the response time budget.
- Each bug fix ships with a regression test that would have failed before the fix.
- Isolation: no shared mutable global state between tests; clean up after each.
- Deterministic tests: no sleeps, no flaky timing; freeze time, inject clocks, use hermetic dependencies.
- Keep tests fast; slow suites get targeted/parallel runs.
- Meaningful assertions: not tautologies, not `expect(true)`.
- If a test requires real infrastructure, prefer hermetic equivalents (testcontainers/in-memory/local), and mark integration tests clearly so CI separates them.
- For a change that adds, removes or changes a runtime component or dependency, exercise the failure path: stale cache, duplicate queue delivery, retry storm, health check lie, dependency timeout, partial failure. If the work order has no system design row, report it as a coverage gap. If an external row is `research pending` or unsourced, report it as a coverage gap.

## Risk matrix
Before writing tests, list the rows that can fail:
- every value's source, label, unit, format and default (data provenance)
- every state, status, access state and permission the surface can render
- every optional field combination
- every date, timezone and day/month boundary
- every join, dedupe and count
- every user-facing promise against the code path that runs (copy truth)
- every event ordering, retry, double submit and partial failure
- every runtime component the change adds, removes or changes: cache, queue, retry, health check, rate limit, dependency timeout and observability signal
- every external limit, quota, SLA, retention or failure mode the change depends on, against the cited source
- every load, latency and availability budget the change can affect
- every enforced or inherited limit: the value, the behavior at the limit and one past it
- the cost of every query, loop, payload or render at realistic volume (10,000 rows or 100 concurrent requests, not 3)
- every entry point that reaches the changed surface

For each row, write the observable outcome and the test that proves it. A row with no test is a coverage gap you must report.

## Test map (`TESTING.md`)
For a large or generated change (roughly above 400 effective lines, or whenever the plan or review asks), give the reviewer a short map before the test files:

- each suite and the exact command to run it
- what behavior each suite verifies, including fixtures and data types
- what is deliberately not covered or mocked out
- prerequisites and environment needs

Keep it short, around 30 to 50 lines. Put it in the change as `TESTING.md` when the project keeps it in the repository, or publish the same content as a pull request artifact when it does not. Update it when tests change, and make every command in it work from a clean checkout. The map navigates; it is not evidence of passing. Never record a pass result in it as proof: run the commands and report raw output separately.

## Visual QA at three viewports
For a user-visible web UI change, verify the running app at three widths: phone (about 390px), tablet (about 820px) and desktop (about 1440px), or the project's own breakpoints. Use `agent-browser` or `gstack` when available, following that skill.

1. Start the app in a safe disposable environment as in "Run it for real".
2. Capture each changed route at all three widths. When the claim is "nothing changed", capture the baseline from the base commit in a separate worktree and compare.
3. Compare layout, not just presence: overlapping or clipped controls, horizontal scroll, unreadable labels, contrast, tap targets and content that overflows.
4. When subagents are available, give each viewport to an independent critic and have a coordinator filter false positives and confirm findings. A single agent pass is acceptable when they are not.
5. Report viewport, route, expected, observed and the evidence path, and read the screenshots back before claiming a defect. Screenshots prove layout only; still exercise the changed flow once.

## Test behavior, not source text
A test that reads a source file and matches strings proves the text exists, not that the behavior is right. It passes on a broken implementation and fails on a correct refactor. Use source-pin tests only for wiring and security invariants, such as "this route calls the guard before the mutation". Logic, money, time, state, copy and cardinality need behavioral tests through the real interface.

## Verification ladder (use highest available)
1. Typecheck
2. Lint
3. Unit tests
4. Integration tests
5. Build
6. Static analysis / security scanner
7. Run it for real (below)

## Run it for real
Tests prove what they assert; they do not prove the feature works. When a change
affects something a user or another system sees, run the real thing once:

1. **Find how the project runs.** README, `AGENTS.md`, package scripts,
   Makefile, existing launch configs. Reuse them; do not invent a new way.
2. **Prove the environment is safe before starting anything.** Inspect the
   environment the app will load (env files, config) and confirm:
   - databases point at a local, dev or branch database, not production or a
     database shared with other apps;
   - payment keys are test-mode, and email, SMS and other outbound messaging are
     sandboxed or disabled;
   - no real user or patient data will be read or written.
   If you cannot confirm all of this, **stop and report**; do not run it.
3. **Start it the way users do**, in that disposable environment: local dev
   server, CLI on a temp directory, a test/sandbox account, the simulator.
4. **Drive the changed path** end to end: the request, the click, the command,
   the webhook. Include one failure path (bad input, missing permission).
5. **Observe, do not assume:** response bodies and status codes, logs, screenshots
   or page text, files written, rows changed.
6. **Compare against a baseline** when the claim is "nothing changed": capture
   the same observation from the base commit in a **separate worktree** (never
   by stashing or switching branches in the tree someone is working in), then
   diff it against the change.
7. **Clean up** what you started (servers, temp data, test accounts you created).

Report it like any other evidence: what you ran, what you observed, PASS/FAIL.
If the app cannot be run here (missing env, secrets, devices), say exactly what
is missing instead of claiming it works.

## Evidence report sketch
- Command run: `npm test`
- Result: 42 passed, 0 failed
- Acceptance criteria: each criterion -> PASS/FAIL with command evidence
- Test map: `TESTING.md` path or artifact name and commit OID, when one was produced
- Visual QA: viewports, routes, evidence paths, findings
- Coverage gaps: list of risky behaviors untested

## Checklist
- [ ] Risk matrix written; every risky row has a check or a stated gap
- [ ] Deterministic runner used
- [ ] Behavioral tests, not source pins, for logic, money, time, state and copy
- [ ] Regression test for each fix
- [ ] Edge cases covered (boundaries, invalid input)
- [ ] Tests isolated and deterministic
- [ ] Acceptance criteria verified with evidence
- [ ] Large or generated change has a short `TESTING.md` or PR artifact test map that matches the real commands
- [ ] User-visible web change checked at phone, tablet and desktop widths with evidence, or the gap stated
- [ ] Environment proven safe (no production/shared data, test-mode keys, messaging off) before running the app
- [ ] User-visible changes exercised in the running app, or the gap stated
- [ ] Verification gaps stated explicitly (missing env/command)