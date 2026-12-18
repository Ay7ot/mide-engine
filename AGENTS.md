# AGENTS.md — Mide engine repository

Orientation for any AI agent working **on** this repository. For what
Mide is and how to install it, read `README.md`.

## What this repo is

The public **engine**: rules, editor-neutral agent/skill/command definitions,
per-editor adapters (stdlib Python), a stdlib-only MCP server, and a bash CLI. It contains **no personal data**. User knowledge lives in
a separate data directory (`$MIDE_DATA`, default `~/Mide/data`).

## Layout

| Path | Role |
|---|---|
| `PRINCIPLES.md` | Global engineering principles agents must follow |
| `TESTING.md` | Test suite map; navigates, not evidence of passing |
| `USER.example.md` | Template for the private operator profile (`<data>/USER.md`) |
| `agents/*.md` | Editor-neutral agent definitions (lead + 7 subagents) |
| `skills/*/SKILL.md` | Reusable task playbooks |
| `commands/*.md` | Slash-command workflows |
| `adapters/common.py` | Shared adapter layer: source loader/validator, YAML subset, ownership-tracked Writer, JSON helpers |
| `adapters/<editor>/adapter.py` | One adapter per editor (`opencode`, `claude`); registry in `adapters/__init__.py` |
| `scripts/mide_sync.py` | `mide sync` / `mide health` entry point that runs the adapters |
| `mcp/mide-memory/server.py` | Stdlib-only MCP server over stdio |
| `scripts/mide` | Bootstrap / health / sync / worktree / repo-protect / runtime CLI |
| `scripts/review_preflight.py` | Read-only diff pre-flight: effective size, generated files, duplicates, split warning |
| `runtime/` | Autonomous runtime: store, policy, tick, observers, executor, job kinds, digest |
| `scripts/mide_runtime.py` | `mide runtime` entry point (stdlib Python) |
| `adapters/claude/hooks/mide_guard.py` | PreToolUse guard enforcing agent bash/edit allowlists in Claude Code |
| `tests/fixtures/opencode-v1/` | Frozen pre-migration OpenCode files; golden reference for the OpenCode adapter |
| `tests/` | Hermetic tests. These are what CI runs |
| `evals/` | Agent evals: 10 deterministic tasks, baseline vs current. Not CI; costs model tokens |
| `templates/` | Seed files copied into a fresh data directory |
| `docs/` | `architecture.md`, `adapters.md` (adapter guide), `design/`, and framework ADRs in `decisions/` |
| `.github/ruleset.json` | Branch-protection source of truth for `main` |
| `.github/workflows/ci.yml` | CI: syntax checks, tests, ruleset guard |

## Commands

```sh
bash tests/test_mide.sh          # CLI tests
python3 tests/test_review_preflight.py  # diff pre-flight tests
python3 tests/test_adapters.py  # neutral source, shared layer, OpenCode golden + install
bash tests/test_claude_sync.sh  # Claude Code adapter + guard tests
bash tests/test_mcp.sh          # MCP server tests
python3 tests/test_runtime.py   # autonomous runtime tests (fake systemd, temp dirs)
python3 tests/test_ruleset.py   # ruleset config guard
python3 tests/test_evals.py     # agent eval checks fail on the untouched fixture
bash -n scripts/mide             # shell syntax
mide health                      # verify a local install
mide sync [all|<editor>]         # render + install for each installed editor
mide sync-opencode / sync-claude # aliases for a single editor
mide targets                     # which editors are installed
```

There is no build step and no package manager. Nothing to install.

## Conventions

- **Markdown + editor-neutral frontmatter** (YAML subset: maps, scalars and
  block lists). Agents: `name`, `description`, `role`, `model_tier`, `permissions`,
  `targets.<editor>`. Skills: `name`, `description`. Commands: `description`,
  `targets.<editor>`. Full reference: `docs/adapters.md`.
- **Conventional commits**: `feat:`, `fix:`, `docs:`, `refactor:`, `test:`,
  `chore:`, `perf:`, `ci:`.
- **Shell**: `set -euo pipefail`, no dependencies beyond `git`, `python3`,
  coreutils. Keep every command idempotent and non-destructive.
- **Python**: stdlib only. The MCP server must never require a pip install.
- **Read-only agents stay read-only**: deny `edit`, allow `bash` only for an
  explicit list of read-only commands, with the `"*": deny` default first. Never
  add a git wildcard; deny write forms (push, reset, branch -D, `--output`).
  Deny MCP write tools with `"mcp:<server>": {"*": "deny", ...}` per server; the
  current read-only agents restrict `mide-memory` (researcher keeps
  `record_research`, architect keeps `record_decision`). Add a map for any other
  MCP server they can see. An agent with any `mcp:` map also denies every
  configured server it did not map; re-run sync after adding a server. Agents
  with an `mcp:` map also get edit denies for the data root, engine source dirs,
  both editor config dirs and workspace-local agent definitions
  (`.claude/agents`, `.opencode/agents`, `.opencode/agent`). `ask` is rejected;
  server and tool names are literal.
- `agents/`, `skills/`, `commands/` are the single, editor-neutral source of
  truth. Never put an editor's own fields at the top level of their frontmatter;
  use `targets.<editor>`. Editor files are generated by adapters; never
  hand-edit generated output. New editor = new adapter (see `docs/adapters.md`).
- Match surrounding style; do not reformat unrelated code.

## Rules for agents in this repo

1. Read `PRINCIPLES.md` first. It applies here too.
2. Never commit secrets or personal data (§7). The engine is public.
3. Change behavior → update docs (`README.md`, `docs/`). Change protection →
   update `.github/ruleset.json`.
4. Run the tests before proposing a change. CI runs the syntax checks plus
   everything in `tests/`.
5. Do not push directly to `main` unless you are acting as the repository admin.
   Contributors open a PR; CI must pass.
6. Persist significant decisions as ADRs in `docs/decisions/`.
7. Non-trivial changes require independent review before merge. Use the review
   gate in `agents/lead.md`: review packet, allowlisted verification, and the
   cross-boundary pass. Sensitive paths also get security review.
8. System design gate: any change that adds, removes or changes a runtime
   component, external or internal dependency, cache, queue, background job,
   data store, public API or cross-service call includes the
   `system-design-review` component table in the work order, and the reviewer
   runs the matching pass. The researcher supplies sourced external component
   facts in parallel; external rows may be `research pending` only while the
   researcher is working, and they need a source and date before the plan. The
   `/init-project` baseline may start with `research pending` rows; resolve them
   before the first triggered build. Classify it by blast radius, not code size.

9. The autonomous runtime is opt-in. Never run `mide runtime install`, enable
   the timer, or touch the real `~/.mide/runtime` in a test or CI step. Tests
   set `MIDE_RUNTIME_HOME`, `MIDE_DATA`, `MIDE_RUNTIME_UNIT_DIR` and
   `MIDE_SYSTEMCTL` to temporary paths and use the fake systemd adapter.

## Memory

When a compatible MCP client is configured, use the `mide-memory` tools
(`get_project_context`, `search_decisions`, `record_decision`, `record_task`, …)
to read and update project memory. The engine repo itself is registered in
Mide as the `mide` project.
