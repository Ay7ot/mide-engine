# ADR: Autonomous runtime M0, timer plus transient units plus SQLite

- Status: Accepted
- Date: 2026-12-10
- Deciders: Operator, Mide lead
- Builds on: `docs/design/autonomous-runtime.md`, `PRINCIPLES.md` section 13

## Context

Mide is on-demand: work waits for a person to open a session, state an intent
and supervise it. The operator wants standing objectives that continue without
a new instruction per task. The obvious shape, a TypeScript service with
PostgreSQL, Redis and BullMQ, is correct for a multi-host product doing
thousands of jobs a day. This is one operator, tens of jobs a day, on a 16 GiB
slice that also serves production traffic, and the operator's stated default is
filesystem, Git, SQLite and Python before new infrastructure.

A prior incident set the bar: an unbounded build drained host swap for 15 hours
and made the box unresponsive. Resource governance is a design input, not a
later hardening step.

## Decision

1. The scheduler is a systemd user timer every two minutes. It runs a
   short-lived `mide-runtime tick`; there is no long-lived daemon. A crashed
   tick costs one cycle, not the queue.
2. Each job runs as its own transient systemd user unit with its own cgroup:
   `MemoryMax`, `MemorySwapMax`, `CPUQuota`, `TasksMax`, `RuntimeMaxSec`. The
   store transition and the unit name both prevent a double launch.
3. One SQLite database in WAL mode is the durable store, with
   `synchronous=FULL` on dispatch. Markdown in the data directory stays the
   human record. There is no Postgres, Redis, queue broker or metrics stack.
4. Runtime jobs use the free model tier. The governor is tokens, wall clock,
   concurrency and job count, not a dollar budget.
5. Autonomy is capped at L0 and L1 until M2. L2 requires a container sandbox,
   because an unattended agent with a shell can read credentials in the home
   directory, and a worktree is not a security boundary.
6. A job is done only when an artifact exists, a deterministic check ran, no
   permission request was rejected, and the verdict row is written. A
   non-interactive permission rejection is a `blocked` signal, not a success.

## Alternatives

- **TypeScript, PostgreSQL, Redis, BullMQ, OTel.** Rejected for v1 on volume,
  operational surface and the operator's stated preference. The upgrade
  triggers are written down: two hosts or 50 writes/s for Postgres, one worker
  host or 200 jobs/day for a queue, more than one host for metrics.
- **A long-lived Python daemon supervising subprocesses.** Rejected: one crash
  strands every in-flight job, and it still needs a supervisor.
- **Cron plus shell scripts.** Rejected: no dedupe, budget ledger, state machine
  or recovery classification.
- **Let the OpenCode server own the lifecycle.** Rejected: it couples durable
  state to the editor version.

## Consequences

- The runtime is opt-in. `mide runtime install` is a separate, explicit action;
  merging the code does not start a timer.
- Two-minute reaction floor. Acceptable for a digest and CI triage; not a
  sub-second event system.
- `io` is not delegated by the user manager on this host, so per-job IO caps do
  not exist. IO is bounded by the slice and by concurrency 2.
- A user-manager restart kills user units and rootless containers. Recovery is
  a normal path: the next tick marks the job abandoned and retries once.
- The container sandbox is a hard prerequisite for L2, not an optimization.
- Free-tier rate limits are still unsourced; they gate M1, not M0.

## System design summary

| Component | Removes | Introduces | Signal | Rollback |
|---|---|---|---|---|
| Timer | forgotten work | missed or doubled ticks | last-tick age | stop timer |
| Tick | a daemon that strands jobs | cold start, 2 min latency | tick log | stop timer |
| SQLite store | no durable queue | single-writer contention | busy errors, integrity check | restore backup |
| Transient unit | uncapped jobs | unit sprawl | `list-units` | stop unit |
| Worktree | two writers on one tree | disk growth | `worktree list` | prune |

Verified on the host on 2026-12-10: the user manager delegates `cpu memory
pids`; a transient unit accepts all five properties; a real tick ran a job to
`succeeded` with artifacts and left no unit behind. Full engine suite green.
