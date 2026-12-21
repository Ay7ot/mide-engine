# Testing map

This file maps the test suites and what each one verifies. It navigates; the
raw command output is the evidence. CI runs the same suites.

## Commands

```sh
bash -n scripts/mide scripts/eng
python3 -m py_compile mcp/mide-memory/server.py mcp/engineering-memory/server.py \
  scripts/mide_sync.py scripts/eos_sync.py scripts/mide_runtime.py \
  scripts/review_preflight.py runtime/*.py adapters/common.py \
  adapters/opencode/adapter.py adapters/claude/adapter.py \
  adapters/claude/hooks/mide_guard.py adapters/claude/hooks/eos_guard.py
bash tests/test_mide.sh
python3 tests/test_review_preflight.py
python3 tests/test_adapters.py
bash tests/test_claude_sync.sh
bash tests/test_mcp.sh
python3 tests/test_runtime.py
python3 tests/test_evals.py
python3 tests/test_ruleset.py
```

## What each suite verifies

| Suite | Verifies |
|---|---|
| `tests/test_mide.sh` | CLI usage, health, isolated data paths, alias migration, worktree lifecycle, repo-protect stubs |
| `tests/test_review_preflight.py` | diff pre-flight arithmetic, generated/lock/vendor exclusion, byte-identical duplicates, renames, binary and unicode paths, sitting pace, option-like ref rejection, non-UTF-8 output, untracked and staged edge cases |
| `tests/test_adapters.py` | editor-neutral source and YAML parser, skill/command contract checks, OpenCode v1/v2 rendering, permission maps, read-only git, MCP tool allowlists, install and ownership |
| `tests/test_claude_sync.sh` | Claude Code adapter output, model tiers, guard hook allow/deny behavior, MCP hooks, legacy migration, health checks |
| `tests/test_mcp.sh` | `mide-memory` MCP JSON-RPC tools, state/task behavior, legacy env and DB migration, path and permission safety |
| `tests/test_runtime.py` | autonomous runtime store, policy, tick, observers, executor, digest, fake systemd units, CLI |
| `tests/test_evals.py` | eval task harness self-check (core and review suites): every task check fails on the untouched fixture, review fixtures keep green tests, and review checkers accept a correct review and reject a wrong verdict, without calling a model |
| `tests/test_ruleset.py` | `.github/ruleset.json` branch protection policy guard |

## Deliberately not covered

- Live GitHub API, Vercel, or `gh pr-artifact` network calls. Those are verified
  by CI on the pull request and by the lead during review.
- Real systemd units and the real `~/.mide/runtime`; tests use fake systemd and
  temporary `MIDE_RUNTIME_HOME` paths.
- Model calls in `evals/`; only the deterministic self-check runs in CI.
- Browser rendering and visual QA. UI changes must still capture three-viewport
  evidence during verification.
