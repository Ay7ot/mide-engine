# Agent evals

Phase 0 of the subagent review: a deterministic task-completion harness that
compares agent configurations before and after a routing change.

This is **not** part of CI. It calls real models, costs real tokens, and takes
minutes. CI still runs `tests/`, which covers the engine's mechanics.

## What it measures

For each task it records:

- pass/fail against a deterministic check (tests, imports, file contents, scope)
- wall clock and session duration
- cost, input/output/reasoning tokens
- number of subagent sessions

OpenCode stores those in `session_v2`. The runner reads the root session and its
children, so a handoff-heavy workflow shows up in the numbers.

## Quick start

```sh
python3 evals/run.py --self-check          # every check must fail on the untouched fixture
python3 evals/run.py --config current --tasks typo --runs 1   # smoke one run
python3 evals/run.py --config both --runs 1 --flatten-model opencode-go/mimo-v2.6-flash
python3 evals/run.py --report
```

`--flatten-model` puts every agent on one model. Use it for comparisons: the
model tier is then constant. Always pass `--model` as well. OpenCode's root run
does not reliably apply the agent's `model` field, and without `--model` it falls
back to a free default and retries for minutes on a 503. The first real run costs
money. Start with one task, then widen.

## Isolation

Each config gets its own:

- engine copy: `baseline` is `git archive HEAD`, `current` is the working tree
- `HOME`, with `~/Mide` pointing at that engine copy
- OpenCode config dir (`XDG_CONFIG_HOME`), synced by `mide sync opencode`
- data dir for `mide-memory` (`MIDE_DATA`)

The provider auth and session DB are shared through a symlink to the real
`~/.local/share/opencode`, so sessions are recorded in the normal place. Runs
use `--standalone` to avoid the background server. Remote MCP servers are not
installed in the eval config; the sandbox is offline by prompt and by config.

Each run gets a fresh copy of `evals/fixtures/pyapp` in its own git repo, so the
agent's diff and `git status` behave normally.

## Tasks

| id | Complexity | What it checks |
|---|---|---|
| `typo` | simple | exact fix, no collateral change, tests still pass |
| `feature-clamp` | moderate | new export, boundary behaviour, tests |
| `bug-average` | important | failing test fixed, tests untouched |
| `repo-map` | moderate | map file with stack, entry points, test command, conventions |
| `architecture-export` | complex | ADR with alternatives, tradeoffs, failure modes, recommendation |
| `plan-export` | complex | phased plan, 3+ tasks, dependencies, acceptance criteria |
| `security-sql` | important | seeded SQL injection found, scoped report |
| `review-offbyone` | important | seeded off-by-one found, verdict, no fixes |
| `research-retry` | moderate | correct facts from bundled docs, source cited |
| `refactor-rename` | complex | symbol renamed everywhere, tests pass |

`--self-check` proves no check passes on the untouched fixture.

## Review protocol suite (single reviewer vs panel)

`--suite review` adds 20 tasks: ten review scenarios x two protocols. Each
scenario commits a small change on a `base` tag; the agent reviews `base..HEAD`
and writes `REVIEW.md`. The `single` variant invokes one reviewer; the `panel`
variant loads `panel-review` and spawns four independent lens reviewers, then
synthesizes. Both share the fixture, check and the same model configuration;
only the protocol instruction differs.

| Scenario | Seeded defect (expected finding) |
|---|---|
| `review-*-state` | `cancelled` status renders under the wrong label |
| `review-*-time` | next-charge date ignores the customer timezone offset |
| `review-*-cardinality` | total counts lines instead of line quantities |
| `review-*-money` | retry drops the idempotency key and can double charge |
| `review-*-system-design` | `lru_cache(maxsize=None)` with no invalidation or bound |
| `review-*-data` | profile currency is hardcoded instead of read from the user |
| `review-*-limits` | upload docstring promises a 5 MB cap; the defined `MAX_BYTES` is never checked |
| `review-*-cost` | per-customer lookup loads every order and filters in memory, with no query bound or pagination |
| `review-*-offbyone` | `last_n(items, 0)` returns every item |
| `review-*-clean` | no defect; must APPROVE without a blocker (false-positive check) |

Every prompt includes a work order, acceptance criteria, the changed-file list,
the system design block and raw test output, so the reviewer packet covers the
plan, acceptance criteria, system design evidence and verification (pre-flight,
project rules and sensitive-path flags are not part of the eval packet). A
defect scenario passes when `REVIEW.md` ends with
`Verdict: CHANGES REQUESTED`, has a `Location:` line for the expected path with
a matching finding near it, and the reviewer changed, deleted or added no source
files. The clean scenario passes when the verdict is `APPROVE` with no blocker.
The fixture's own tests pass in every scenario, so the defect is not caught by a
failing test.

Start small, then widen. These commands call real models; use one model
configuration for both protocols (`--model` and `--flatten-model`):

```sh
python3 evals/run.py --self-check
python3 evals/run.py --config current --suite review \
  --tasks review-single-state,review-panel-state --runs 1 \
  --model opencode-go/mimo-v2.6-flash --flatten-model opencode-go/mimo-v2.6-flash
```

For a 2 to 3 day test, run a subset each day with the same model flags (for
example one protocol pair per lens, or all scenarios with `--runs 1` per day).
Rows append to `results.jsonl` with UTC timestamps and the protocol/scenario
metadata; `--report --since YYYY-MM-DD` slices the window and adds a
per-scenario `single` vs `panel` table with pass rate, cost, wall clock and
subagent count.

Decision rule (recorded in `docs/decisions/2026-12-21-panel-review-and-review-eval.md`):
switch the default to the panel only if the window shows higher protocol pass
rate (seeded-defect recall without clean-change false blockers) at an acceptable
cost and wall-clock increase. Until then the single reviewer stays the default.
Ten scenarios is a small sample; repeat any scenario where the protocols
disagree before treating it as a result.

## Results

`/tmp/opencode/mide-evals/results.jsonl` by default, one row per run. Override the
work root with `MIDE_EVAL_WORK`. `--report` prints a per-task table with pass
rate, median wall clock, median cost and median subagent count, then lists tasks
where the two configs disagree.

The work root is deliberately outside the engine repo: OpenCode walks up to the
enclosing git repository, so a sandbox nested under the engine would make the
engine the project.

Repeat a differing task before believing it. One run hides flakiness; Anthropic's
own case study saw a regression in one run out of two.

## Adding a task

Add a `Task` to `evals/tasks.py` with a `prompt`, an optional `setup(root)`, and
a `check(root, baseline)`. Keep the check deterministic. Run `--self-check`
before using it for real.
