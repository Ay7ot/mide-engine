# Autonomous Runtime, M0 Implementation Plan

Status: implemented on `feat/runtime-m0`, pending independent review. Date
2026-12-10. Parent spec:
[`autonomous-runtime.md`](autonomous-runtime.md). Milestone M0 only.

## Goal

Prove the platform before any model is involved: a durable job store, a
two-minute tick, per-job resource caps, crash recovery, a global pause, and a
readable status. No agent invocation is required to pass M0.

## Why this order

The expensive failures are platform failures: two ticks scheduling the same job,
a unit escaping its memory cap, a crashed job that stays "running" forever, a
pause that does not pause. All of them are testable with a job that writes a
file and exits. Ship that first, then add reasoning.

## Entry conditions (closed 2026-12-10)

- Delegation is confirmed for `pids memory cpu`: `MemoryMax`, `MemorySwapMax`,
  `CPUQuota`, `TasksMax` and `RuntimeMaxSec` are settable per transient unit.
  `io` is not delegated, so there is no per-job IO cap. Sources: spec section 24.
- SQLite WAL: one writer, `busy_timeout=5000`, `synchronous=FULL` for dispatch.
- Timer: `OnCalendar` with `Persistent=true` and `AccuracySec=1s`; a running
  service is not restarted by its own timer, and the store lock covers manual
  ticks.
- If delegation is missing on a future host, stop and reopen the design. The
  per-job cap is the reason this shape was chosen.

## In scope

Store and schema, policy loader, tick loop with a single-writer lock, systemd
adapter (real and fake), executor, two job kinds (`health-snapshot`,
deterministic; `fake`, test-only), ledger and caps, CLI, unit files with
idempotent install, digest, tests, ADR.

## Out of scope

Observers, opportunities, scoring, any model call, the `runner` agent, draft
PRs, the container sandbox, a web UI, Postgres, Redis.

## Tasks

| ID | Task | Depends on | Acceptance |
|---|---|---|---|
| T1 | Store: schema, migrations, WAL, backups | none | `mide runtime init` twice is a no-op; schema version row; `PRAGMA integrity_check` ok; WAL plus `synchronous=FULL` and `busy_timeout=5000` set on every connection; a corrupt DB is detected and refused, not overwritten |
| T2 | Policy loader: levels, caps, schedule | T1 | Missing or invalid `policy.json` fails closed with a clear error; unknown keys rejected; defaults documented. Grants and per-kind cooldowns are deferred to M1/M2 and recorded here, not silently dropped |
| T3 | Tick: lock, reconcile, heartbeat, events | T1, T2 | Two concurrent ticks launch at most one unit; a job whose unit is inactive and heartbeat stale is marked `failed (abandoned)`; heartbeat row updates each tick |
| T4 | Systemd adapter: `run_unit`, `is_active`, `stop_unit`, list | T3 | Fake adapter drives tests without systemd; real adapter verified on the host; unit names are `mide-job-<id>` and `--collect` is set; no `IOWeight` is attempted because `io` is not delegated |
| T5 | Executor: worktree, unit launch, transcript, verdict | T3, T4 | Worktree is created under the sibling convention; the unit's cwd is the worktree; artifacts are written before the worktree is removed; transcript path recorded |
| T6 | `health-snapshot` job | T5 | Writes git status, disk, memory and `agent-guard` readings into `artifacts/<job>/`; exit 0; verdict `succeeded`; no network |
| T7 | `fake` job kind | T5 | Configurable exit code and sleep; used by the failure-injection tests |
| T8 | Ledger and caps | T2, T3 | Admission stops when the daily job or token cap is reached; the job stays queued for the next day rather than rejected; per-objective and global per-objective caps enforced; ledger keyed by UTC date. Token caps are recorded but not exercised until M1 |
| T9 | CLI: `init`, `tick --once`, `status`, `jobs`, `job <id>`, `enqueue`, `pause`, `resume`, `unblock`, `report`, `install`, `uninstall` | T1..T8 | `mide runtime status --json` is valid JSON with a documented key set; every command is idempotent; `mide runtime` is dispatched from `scripts/mide` |
| T10 | Unit files and install | T9 | `install` writes timer and service with `OnCalendar=*:0/2`, `AccuracySec=1s`, `Persistent=true`, reloads, enables and starts; `uninstall` removes only what it wrote; install twice changes nothing |
| T11 | Digest | T9 | `reports/<date>-digest.md` has done, running, blocked, spent; regenerated idempotently |
| T12 | Tests, CI, docs, ADR | all | `tests/test_runtime.py` in CI; README section; ADR recorded; full engine suite green |

## State matrix (job)

`admitted -> queued -> running -> verifying -> succeeded | failed`, plus
`failed -> queued` (retry, at most once), `failed -> blocked`, `blocked ->
queued` (human), `admitted -> rejected` (policy or budget). Illegal transitions
raise and are covered by tests. `verifying` is present in M0 even though the
check is trivial, so M1 and M2 do not reshape the machine.

## Data map

| Value | Source | Unit and format | Null behaviour |
|---|---|---|---|
| `tokens_in`, `tokens_out` | run output if present, else 0 | integer | 0, flagged `usage_unknown` |
| `duration_ms` | unit start and end timestamps | integer ms, UTC | null while running |
| `memory_max` | policy | bytes | required, no default |
| `score` | not used in M0 | n/a | n/a |
| `cost_usd` | always 0 on the free tier | integer cents | 0 |

## Time map

- Tick interval 2 minutes; a tick older than 10 minutes alerts.
- Staleness threshold for a running job: 2 ticks without a heartbeat.
- `RuntimeMaxSec=45m`; a unit past it is killed by systemd, not by the tick.
- Ledger day boundary is UTC midnight, stated in the status output so nobody
  reads a local-day number as a UTC-day number.
- Timers use `OnCalendar=*:0/2` with `Persistent=true`; missed runs collapse
  into one catch-up tick.

## Money and concurrency

No model call, so no spend. Caps are tokens (2,000,000 per day, 300,000 per
job), job count (20 per day, 6 per objective), wall clock (45m) and concurrency
(2). Double launch is prevented twice: the store transition under
`BEGIN IMMEDIATE`, and the unit name (systemd refuses a duplicate unit). A
job that is already `running` is never relaunched by the tick.

## System design block

Components present: systemd user timer, tick process, SQLite store and outbox,
transient unit, executor, worktree, policy gate, ledger, digest, CLI. Absent:
container sandbox (M2, required before L2), Postgres and Redis (upgrade
triggers in the spec), metrics stack (tens of jobs a day), public API (no
client).

| Component | Removes | Introduces | Signal | Owner | Rollback | Source |
|---|---|---|---|---|---|---|
| Timer | forgotten work | missed and doubled ticks | last-tick age | runtime | stop timer | systemd.timer(5), 2026-12-10 |
| Tick | a daemon that strands jobs | cold start, 2 min latency | tick log | runtime | `systemctl --user stop` | local |
| SQLite store | no durable queue | single-writer contention | busy errors | runtime | restore backup | sqlite.org/wal, 2026-12-10 |
| Transient unit | uncapped jobs | unit sprawl | `list-units` | runtime | stop unit | systemd-run(1), 2026-12-10 |

Top three risks: (1) delegation missing, so caps cannot be set, which voids the
design; (2) a tick that believes it relaunched a live job, fixed by the unit
name and the state transition; (3) a pause that leaves a running unit, fixed by
`pause` stopping active units and the test asserting it.

## Test matrix

| Test | Kind |
|---|---|
| Concurrent ticks, one launch | unit |
| Kill a unit, reconcile, retry once, block | integration, fake systemd |
| Cap fields present on a real unit (memory, swap, cpu, tasks, runtime) | host check, one run |
| Pause stops active units and blocks new ones | unit |
| Budget exhaustion rejects before launch | unit |
| Install twice is a no-op | shell |
| No worktree or container left behind | integration |
| 24h soak: 6+ ticks, heartbeat fresh, swap under 1 GiB | host, manual |

## Definition of done

All tests green in CI, ADR recorded, `mide health` still green, 24h soak clean
on the VPS, and the pause command demonstrated on the live host.

## Rollout

One branch, `mide worktree new runtime-m0`, one writer. Reviewer and security
review before merge, because this adds a background job and a data store. The
timer stays disabled on merge; enabling it is a separate, explicit
`mide runtime install` by the operator.
