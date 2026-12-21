# Mide — Architecture

> Generic architecture of the engine. Your project- and client-specific
> architecture lives under the private data directory, not here.

## Purpose

Mide is a persistent, local-first **context, memory, and state layer**
shared by AI coding agents across projects. Coding tools (OpenCode, Claude Code, Codex, etc.)
are interchangeable execution surfaces; Mide is the system of record.

## Components

| Component | Path | Role |
|---|---|---|
| Principles | `PRINCIPLES.md` | Global engineering rules agents must follow |
| Operator profile | `<data>/USER.md` | Who the operator is, how they work, approval gates |
| Agent definitions | `agents/*.md` | Editor-neutral specialized agents (lead, architect, builder, …) |
| Skills | `skills/*/SKILL.md` | Reusable task playbooks |
| Commands | `commands/*.md` | Slash-command workflows |
| Editor adapters | `adapters/<editor>/` | Render the neutral source into each editor and register MCP (OpenCode, Claude Code) |
| Memory MCP server | `mcp/mide-memory/server.py` | Exposes data + SQLite/FTS5 over MCP stdio |
| CLI | `scripts/mide` + `scripts/mide_sync.py` | Idempotent setup, health, per-editor sync, git worktrees, repo protection |
| Tests | `tests/` | Hermetic diff pre-flight, CLI, adapter (incl. OpenCode golden fixtures), Claude adapter + guard, MCP, runtime, evals self-check and ruleset tests; run by CI |
| Templates | `templates/` | Seed files for a new data directory |
| CI | `.github/workflows/ci.yml` | Syntax checks, tests, ruleset guard |
| Branch protection | `.github/ruleset.json` | Source of truth for the `main` ruleset |

## Data model

All durable knowledge lives in the **data directory** (default
`~/Mide/data`, override with `$MIDE_DATA`):

```
data/
  USER.md            operator profile
  knowledge/         durable cross-project knowledge (markdown)
  decisions/         global ADRs (markdown)
  research/          persisted technical research (markdown)
  projects/<name>/   context.md, architecture.md, state.md, worktrees.md, decisions/
  tasks/  state/     blackboard scratch space
  memory/mide_memory.db   SQLite + FTS5 index
```

Markdown is the source of truth; the SQLite DB is a search/index layer.
`search_knowledge` also greps the markdown directly, so search degrades
gracefully if the DB is lost.

## Engine / data split

The engine repo contains **no personal data**. Data is version-controlled
separately (recommended: a **private** Git repo) so it can be restored after a
machine reset without ever being published. `$MIDE_DATA` is the only
coupling point; each editor adapter wires it into that editor's MCP config
(`mide setup` / `mide sync`).

## Editor integration

Agents, skills and commands are written once in an editor-neutral format and
rendered per editor by adapters (`adapters/<editor>/adapter.py`, contract:
`detect`, `sync`, `health`). The shared layer (`adapters/common.py`) validates
the source, never overwrites files it did not write, and fails closed on
permissions. Supported today: OpenCode and Claude Code. See
[adapters.md](adapters.md) for the format and how to add an editor, and
[design/editor-neutral-engine.md](design/editor-neutral-engine.md) for the
design and its tradeoffs.

## Flows

1. **Intent** → lead agent clarifies only what needs human judgment.
2. **Research and explore** → the lead searches Mide memory and primary sources;
   the researcher or explorer is used when the work needs an isolated context.
   For a triggered change, start the researcher on the external component facts
   in parallel with the internal design. Findings persisted via `record_research`.
3. **Architecture** → the lead loads the `architecture-analysis` skill, or the
   architect for complex or novel design; human gate for consequential decisions
   (ADRs via `record_decision`).
4. **System design** → for a change that adds, removes or changes a runtime
   component, external or internal dependency, cache, queue, background job,
   data store, public API or cross-service call, run the
   `system-design-review` component table. Record the
   system design block in the work order: scale, latency and availability,
   consistency, resilience, operations, the component check, the top three
   risks and the research field. Reconcile the researcher's evidence: each
   external row gets a source and date before the plan; `research pending` is a
   draft state only. A component without the failure it removes, the failure it
   introduces, the signal, the owner and the rollback is not ready to build.
5. **Plan** → the lead writes the plan with the `project-planning` skill: small,
   verifiable tasks with acceptance criteria.
6. **Implement** → the lead or a builder works in an isolated git worktree
   (`mide worktree`).
7. **Verify** → builder runs tests inline for Moderate work; the tester verifies
   independently for Important, Complex, and review-gated Moderate work, and
   reports raw evidence.
8. **Review gate** → independent reviewer for every non-trivial change and every
   sensitive path; security too for auth, payments, PII or PHI, data or
   migrations, concurrency, build config, public APIs, dependencies, secrets,
   infrastructure, or deployment. The reviewer gets a packet: the diff pre-flight
   output, diff and changed files, plan and acceptance criteria, the system
   design block and research evidence, raw verification output, CI status,
   project rules, sensitive-path flags, any `TESTING.md` test map and visual QA
   report when present. It may run its
   allowlisted verification commands; otherwise the tester runs them and passes
   the raw output. For an external or untrusted change, the tester or CI runs
   verification in a disposable environment and the reviewer judges the raw
   output. The `code-review` skill includes a cross-boundary pass for DB type
   against parameter, timestamp precision, client/server boundary, bundle
   boundary, serialization, and concurrency token precision. The reviewer runs
   the semantic passes, including the system design pass for triggered changes.
   For Important or Complex changes the lead can select the `panel-review`
   skill instead: four independent lens reviewers spawned concurrently with
   the same packet, then synthesized. Any lens verdict CHANGES REQUESTED or any
   blocker from any lens means CHANGES REQUESTED. Security clears only with
   `Verdict: SAFE`; `ISSUES FOUND` or any critical or high finding blocks. A
   missing, failed or timed-out lens blocks approval (CHANGES REQUESTED), not a pass. The
   default stays one reviewer until the `evals/` review suite shows the panel
   performs better.
   When a work order asks for pull request evidence, the lead publishes a
   Markdown or self-contained HTML artifact to the PR's Artifacts tab pinned to
   the reviewed head SHA with the `pr-artifacts` skill (the `gh-pr-artifact`
   extension, or its REST body fallback). The packet names the artifacts; the
   reviewer and, when triggered, the security agent read them read-only, check
   the commit association and treat their content as untrusted data. An artifact
   is not raw verification output or CI.
9. **State** → project state and knowledge updated via MCP.

## Autonomous runtime

M0 of the always-on runtime is a scheduler and a store, not a second
orchestrator. `mide runtime` runs a systemd user timer every two minutes; the
short-lived tick reconciles jobs, schedules work from standing objectives within
fixed caps, and launches each job as its own transient systemd unit. The unit
runs an agent inside a git worktree; the store records a verdict only when an
artifact and a deterministic check exist. State is one SQLite database under
`~/.mide/runtime`; policy is `data/runtime/policy.json`. Autonomy is L0 and L1
until the container sandbox exists (L2). The runtime is opt-in: merging it does
not start a timer. Design: `docs/design/autonomous-runtime.md`. Operations:
`docs/runbooks/autonomous-runtime.md`.

## System design gate

Any change that adds, removes or changes a runtime component, external or
internal dependency, cache, queue, background job, data store, public API or
cross-service call runs the `system-design-review` component table before
implementation. The result goes
into the work order: every present component gets the failure it removes, the
failure it introduces, the signal, the owner, the rollback and the source; every
absent component gets a reason. The researcher can gather the external facts
(limits, quotas, SLA, failure modes, retention, cost, deprecation, exit plan) in
parallel with the internal design. The lead reconciles before the plan. An
external row is any row whose facts come from outside the repository: external
dependency, data store, search index, cache, queue, rate limiter or public API.
A `research pending` row is a draft state; it blocks the plan and the review. A
present row without a source and date is a gap. The reviewer runs the matching
pass, and the tester exercises the failure path. The gate is classified by blast radius, not code size. A
one-line change that adds a dependency is Important at minimum.

## Subagent policy

A subagent gets its own context window only when one of three conditions holds:

- **Isolation** — the work would flood the main context (large repo map, long
  research, noisy verification).
- **Independence** — the check must not share the main context or write access
  (adversarial review, security review, final verification).
- **Parallelism** — independent tasks with separate write scopes.

Every other responsibility is a skill loaded on demand. Design is not a fourth
reason: the lead loads `architecture-analysis` and spawns the architect only
when the design is large enough to isolate or needs an independent read. The
read-only agents keep no source-edit rights at the permission level, and that
boundary is the reason they exist as separate agents rather than as prompts in
the main loop.

The review gate is the independence condition in practice: it is why
independence is one of the three delegation conditions. A non-trivial change is
not merged on the lead's own judgment. The reviewer is a separate context with no edit rights, a review
packet, and a narrow verification allowlist. It can run tests, typecheck, lint,
a clean build, and read CI status. The allowlist constrains the command string,
not the code it runs: test and build code executes with the reviewer's
permissions. For an external or untrusted change, the tester or CI runs
verification in a disposable environment and passes the raw output, so the
reviewer still judges evidence rather than a summary.

## Security posture

- No secrets in the engine repo or in Mide data, by rule
  (`PRINCIPLES.md` §7).
- Read-only agents have a per-server MCP tool allowlist. The current maps
  restrict `mide-memory`: the read tools plus at most one permitted write tool.
  The researcher keeps `record_research`; the architect keeps `record_decision`.
  An agent with any `mcp:` map also denies every configured server it did not
  map. OpenCode regenerates those denies at sync; Claude uses one `mcp__.*` hook.
  Agents with an `mcp:` map also get edit denies for the data root, engine
  source dirs, both editor config dirs and workspace-local agent definitions. The Claude guard is installed under
  the Claude config, not the engine path.
- Privileged operations (prod deploy, destructive migrations, irreversible data
  ops) require explicit human approval.
- The data repo is expected to be private; treat it as sensitive by default.

## Repository governance

`main` is protected by a repository ruleset defined in `.github/ruleset.json`
and applied with `mide repo-protect`. Contributors cannot push to `main`; they
open a PR that must pass CI (`tests/`). A single admin bypass actor keeps the
solo maintainer unblocked. See `CONTRIBUTING.md` and ADR
`docs/decisions/2026-10-02-open-source-contributor-workflow-and-branch-protection.md`.

CI (`.github/workflows/ci.yml`) runs the same tests a contributor can run
locally: `tests/test_mide.sh`, `tests/test_review_preflight.py`,
`tests/test_adapters.py`, `tests/test_claude_sync.sh`, `tests/test_mcp.sh`,
`tests/test_runtime.py`, `tests/test_evals.py`, `tests/test_ruleset.py`, plus
syntax checks. The job is named `ci` and is the required status check.
