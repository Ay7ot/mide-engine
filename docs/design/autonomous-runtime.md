# Mide Autonomous Runtime, Architecture v1

Status: **approved 2026-12-10.** M0 merged at `8826297`. M1 (observers and
opportunities, the observe half) is implemented on `feat/runtime-m1`, pending
review. External component facts were sourced on 2026-12-10 and are recorded in
section 24; the only row still open is the free-tier model terms, which gates
M1 rather than M0.

## 1. Purpose

Mide today is an on-demand system. The operator opens a session, states an
intent, and the lead agent works until the intent is satisfied. The runtime
described here changes the starting point: Mide holds **standing objectives**,
observes the workspace on its own clock, decides what is worth doing, and does
authorized work without a new instruction per task.

This document specifies that runtime only. It does not specify a new agent
framework, a web application, or a rewrite of the orchestrator. The existing
agents, skills, review gate, memory server and worktree tooling stay as they
are and become the runtime's execution layer.

## 2. Problem

The operator's machine is no longer the bottleneck; attention is. Work that is
already authorized stays undone because it needs a person to notice it, start a
session, and supervise. Three concrete cases:

- A CI failure on a repository the operator owns sits red overnight.
- A dependency advisory appears and nobody triages it.
- An objective is half finished and no worker is assigned to it.

An always-on engine can also fail in the opposite direction: burn budget
producing motion that nobody wanted, or degrade the host it shares with
production apps. Both failure directions are designed against here.

## 3. Goals and non-goals

**Goals**

1. Continue authorized work when no client is connected.
2. Prefer noticing over acting: every action traces to an objective, a budget
   and an acceptance test.
3. Survive a crash without corrupting state and without silently dropping work.
4. Stay inside a fixed resource and money envelope, with a single command that
   stops everything.
5. Produce a record the operator can read in under a minute each morning.

**Non-goals for v1**

- No autonomous merge, deploy, production data change or credential change.
- No new UI. The phone reads a digest and runs a CLI through the existing
  OpenCode path.
- No multi-host operation, no Kubernetes, no message broker.
- No self-modification of the production runtime. Improvements are proposals
  until a human approves them.

## 4. Constraints, measured on the host (2026-12-10)

These are facts from the machine, not assumptions.

| Constraint | Value | Consequence |
|---|---|---|
| Host | Reference VPS, 48 GB plan, Ubuntu 24.04, kernel 6.8, 12 vCPU, 47 GiB visible | Shared with production containers and Caddy; RAM is not the scarce resource |
| Agent slice | 16 GiB RAM, 4 GiB swap, `CPUQuota=400%`, `IOWeight=50` | Hard ceiling on the runtime. Raised to 16 GiB after the 2026-12-10 incident; changing it needs root |
| Privilege | unprivileged user, no sudo, no production Docker socket | Cannot install system packages; rootless Docker only |
| Persistence | `Linger=yes`, systemd 255 user manager | User units and timers run without a login session |
| OpenCode | Already a background service on `127.0.0.1:49374`, `opencode run` is scriptable | Execution layer exists; do not build one |
| Disk | 324 GiB free | Artifacts and transcripts are affordable, with retention |
| Prior incident | 2026-12-10: an unbounded 15h build drained host swap and made the box unresponsive | Resource governance is the top design risk, not an afterthought |
| Operator preference | Filesystem, Git, SQLite, shell/Python before new infrastructure | Frames the stack choice in section 18 |

## 5. What already exists and is reused

| Capability | Existing asset | Runtime use |
|---|---|---|
| Execution | `opencode serve` background service, `opencode run --agent --session --format json --archived` | Launch one agent invocation per job |
| Procedure | `agents/`, `skills/`, `commands/` | The agent still follows the same playbooks |
| Knowledge | `mide-memory` MCP over markdown + SQLite | Objectives, lessons, digests are written where agents already read |
| Workspace | `mide worktree new` | One isolated checkout per job |
| Verification | tester and reviewer agents, deterministic test commands | The completion contract |
| Benchmarks | `evals/` harness (10 tasks, baseline vs current) | Promotion gate for self-improvement |
| Resource valve | `agent-guard` timer, `agent-build` timeout wrapper | Backpressure signal and last-resort kill |
| Delivery | `gh` authenticated as the operator | Draft PRs, never merges |
| Supervision | systemd user manager with linger | Timers, restart, per-unit cgroup limits |

## 6. Component view

```mermaid
flowchart LR
  accTitle: Autonomous runtime components
  accDescr: A systemd user timer runs a short-lived tick process that reads and writes a SQLite store and launches each job as an isolated transient unit running an agent in its own worktree.
  subgraph host["Reference VPS, agent user, 16 GiB slice"]
    timer["systemd user timer<br/>every 2 min"] --> tick["mide-runtime tick<br/>Python stdlib, short lived"]
    tick --> store[("runtime.db<br/>SQLite WAL")]
    tick -->|"admit job"| unit["transient unit<br/>mide-job-N"]
    unit --> oc["opencode run<br/>runner agent"]
    oc --> wt["git worktree<br/>one per job"]
    wt --> out["branch, draft PR, artifacts"]
    tick --> obs["observers<br/>git, gh, health"]
    obs --> tick
    tick --> digest["digest + notify"]
    cli["mide-runtime status"] --> store
  end
  gh["GitHub API"] --> obs
  llm["Model provider"] --> oc
  mem["mide-memory MCP"] --> oc
```

The runtime adds exactly two things that do not exist today: a **store** and a
**scheduler**. Everything that thinks or writes code is the current system.

## 7. The two loops

**Slow loop.** A systemd user timer fires every 2 minutes. It runs
`mide-runtime tick`, a short-lived Python process that:

1. takes a single-writer lock on the store;
2. reconciles jobs the store thinks are running against systemd;
3. runs due observers and writes events and opportunities;
4. scores opportunities and admits at most `max_concurrent - active` jobs;
5. launches each admitted job as a transient systemd unit;
6. writes a heartbeat and exits.

The tick process is not long-lived. A crash loses one tick, not the queue, and
the next tick reconciles. Short-lived ticks are the reason there is no daemon to
supervise, no idle RSS, and no single process whose death strands in-flight
work.

**Fast loop.** Each job is its own transient unit (`systemd-run --user`), so it
has an independent lifecycle and its own cgroup limits. The unit runs
`opencode run` with the `runner` agent inside a fresh worktree, with a fixed
task template, and writes its verdict to the store.

```mermaid
sequenceDiagram
  accTitle: One scheduler tick
  accDescr: The tick locks the store, reconciles running jobs, observes sources, scores opportunities, admits within the caps, and releases the lock.
  autonumber
  participant T as Timer
  participant R as Runtime tick
  participant D as runtime.db
  participant S as systemd
  participant A as Agent job
  participant G as GitHub
  T->>R: fire
  R->>D: BEGIN IMMEDIATE, take lock
  R->>S: is-active mide-job-*
  R->>D: reconcile stale jobs
  R->>G: poll with ETag
  G-->>R: events and opportunities
  R->>D: upsert fingerprint, score
  R->>D: read budget and free slots
  R->>S: systemd-run mide-job-N
  S->>A: opencode run, capped
  R->>D: mark running, release lock
  A->>D: heartbeat, then verdict
```

## 8. Durable state

Vocabulary, fixed here so later documents do not drift:

- **Objective**: a standing mandate. Scope, autonomy ceiling, budget, success
  condition. Persists until completed, cancelled or superseded.
- **Opportunity**: an observed condition that might justify work. It is not a
  job until admitted.
- **Job**: an admitted unit of work. Owns a workspace, a budget, an acceptance
  test and a state machine.
- **Run**: one agent invocation inside a job. A retry is a new run.
- **Verdict**: the result of verification, with artifact paths.

Storage is one SQLite database in WAL mode at `~/.mide/runtime/runtime.db`,
machine-local and not synced to the Mac. Markdown remains the human-readable
record, written through `mide-memory`, so the store is rebuildable in the same
spirit as the existing memory index.

Durability: WAL with `synchronous=FULL` on the dispatch transaction and
`busy_timeout=5000`. The volume is tens of transactions a day, so paying one
fsync is cheap; WAL `NORMAL` is rejected because this store is the authority for
whether a unit was launched, and losing that row on power loss would orphan a
running job.

| Table | Purpose |
|---|---|
| `objectives` | id, name, status, scope JSON, max level, budget JSON, success condition |
| `opportunities` | id, objective, `fingerprint` UNIQUE, kind, source, payload, score, state, cooldown |
| `jobs` | id, objective, opportunity, kind, level, repo, worktree, branch, unit, state, attempt, budget, cost, timestamps, verdict, artifact dir, error class |
| `runs` | id, job, agent, model, exit code, tokens, cost, transcript path |
| `events` | append-only outbox: ts, kind, source, payload, consumed |
| `budget_ledger` | day, objective, jobs, tokens |
| `heartbeat` | one row: last tick, version, mode |
| `locks` | name, holder, expiry |
| `lessons` | scope, text, evidence job ids, promoted at |

Files under `~/.mide/runtime/`: `artifacts/<job>/` (prompt, transcript, diff,
test log, verdict), `logs/tick.jsonl`, `logs/job-<id>.jsonl`,
`reports/<date>-digest.md`, `policy.json`, and a `PAUSE` flag.

`policy.json` lives in the private data repo (`data/runtime/policy.json`) so it
survives a machine reset and is versioned, while the job store stays local.

## 9. Job lifecycle

```mermaid
stateDiagram-v2
  accTitle: Job lifecycle
  accDescr: A job is admitted from an opportunity, queued, run in a capped unit, verified, then succeeds, retries, or blocks for a human.
  [*] --> admitted: score above threshold
  admitted --> queued: budget and slot available
  admitted --> rejected: policy says no
  queued --> running: unit started
  running --> verifying: agent exit 0
  running --> failed: nonzero exit or timeout
  verifying --> succeeded: acceptance passes
  verifying --> failed: acceptance fails
  failed --> queued: retryable, attempts left
  failed --> blocked: retry exhausted
  blocked --> queued: human unblocks
  succeeded --> [*]
  blocked --> [*]: operator dismisses
  rejected --> [*]
```

Rules:

- One opportunity produces at most one active job per fingerprint.
- Retry is bounded: one automatic retry, then `blocked` with the failure
  classification attached. Retrying an unchanged failure is not progress.
- A job whose unit is inactive while its heartbeat is older than two ticks is
  marked `failed (abandoned)` and handled by the retry rule.
- `blocked` is the only state that requires a human, and it is what the morning
  digest leads with.

## 10. Autonomy model

Levels are enforced in the tick before a unit starts, and again in the
`runner` agent's permission profile. A prompt instruction is advisory; the
level check is code.

| Level | Name | Allowed | Denied |
|---|---|---|---|
| L0 | Observe | Read repos, git, GitHub, service health, logs | Any write outside runtime artifacts |
| L1 | Recommend | Write Mide documents, open issues, send notifications | Repo writes, branches, PRs |
| L2 | Act in isolation | Branch, commit, push branch, open draft PR, run tests | Merge, deploy, prod data, credentials |
| L3 | Act on grant | Merge an approved PR, deploy to a named environment, reversible ops | Anything outside a standing grant, or irreversible |
| L4 | High impact | Nothing automatic | Production data, money, credentials, runtime core |

Grants are scoped per objective: `repo`, `action class`, `max level`,
`budget`, `expires`. An agent with read access to a repository does not thereby
get deploy rights. Launch refuses when the job level exceeds the objective
ceiling, the action is not granted, or the budget is exhausted, and records the
refusal as an event.

The code also enforces a hard ceiling of L1 (`RUNTIME_MAX_LEVEL`) until the M2
sandbox exists, independent of what an objective grants. A policy that says
`max_level: 4` cannot admit a level-2 job today.

## 11. Objectives and opportunities

Triage is deterministic, not a model call. This is the answer to "an expensive
notification system": reasoning is spent only on admitted work.

Rules produce opportunities from events, for example: CI red on the default
branch, PR open with no review for 24h, dependency advisory above a severity
floor, objective with no active job for 7 days, service health failing twice.

Scoring uses a fixed formula with inputs from the policy file:

```
score = impact * urgency * confidence / max(cost, 1)
```

`impact` and `urgency` come from the rule and the objective, `confidence` from
how much context the runtime has, `cost` from the last N runs of that kind.
Dedupe is a stable fingerprint (rule + repo + commit or issue id) with a
per-kind cooldown, default 6h, so a red pipeline does not create a job every
tick.

## 12. Execution, isolation and recovery

- **Workspace**: a git worktree per job, named `mide-<job>-<slug>`, removed
  after artifacts are saved.
- **Isolation**: L0 and L1 jobs run as the user with a deny-first profile.
  **L2 jobs run inside a rootless container** that mounts only the worktree,
  not the home directory, and not the Docker socket. Worktree-only isolation is
  not sufficient for unattended code execution: the agent has a shell, and the
  host holds `.env` files and credentials. This is a prerequisite for L2, not
  an optimization added later.
- **Limits**, per unit: `MemoryMax=6G`, `MemorySwapMax=1G`, `CPUQuota=200%`,
  `TasksMax=512`, `RuntimeMaxSec=45m`. IO weight is **not** delegated to the
  user manager on this host (the delegated controllers are `pids memory cpu`),
  so per-job IO control does not exist; IO is bounded only by the slice quota
  and by concurrency 2.
- **Version pin**: `opencode` stays at 2.4.6 until the HTTP API has a published
  stability policy. The runtime talks to `opencode run --format json`, not to
  the HTTP API, so an upgrade is a deliberate change with a test run.
- **Concurrency**: `max_concurrent = 2`. A third job waits for a slot.
- **Backpressure**: no job starts while `agent-guard` reports swap above 2 GiB.
- **Cleanup**: the unit's cgroup kill removes children; a job-scoped label
  (`mide.job=<id>`) is used to stop any container it started. A job that
  leaves a container behind fails verification.
- **User-manager restart**: restarting the user manager kills every user unit,
  and the rootless Docker daemon is a user unit, so containers do not survive
  it. The next tick reconciles any job whose unit is gone to
  `failed (abandoned)`. Recovery is a normal path here, not an edge case.
- **Recovery**: the external state (branch, commits, artifacts) is durable and
  reused. The model's in-flight reasoning is not checkpointable, so a retry
  re-runs with a compacted context rather than pretending to resume. The
  document says "recoverable, not resumable" on purpose.

## 13. Completion contract

A job is not done because the agent says so. It is done when:

1. the expected artifact exists (branch, diff, report file, or PR URL);
2. the declared deterministic check ran and its raw output is stored;
3. an independent reviewer pass or a second run reached the same verdict for
   L2 changes;
4. no permission request was rejected during the run. Non-interactive
   `opencode run` does not block on `ask`: it rejects the request and lets the
   model continue, so a run can exit 0 having silently skipped a step. A
   rejection is a `blocked` signal, never a success. Sensitive paths are `deny`
   rather than `ask`, so the rejection is explicit rather than silent;
5. the verdict row is written, with artifact paths.

Anything else becomes `failed` with a classification, never `succeeded`.

## 14. Learning and self-improvement

Three kinds, kept separate because they carry different risk:

| Kind | Example | Promotion |
|---|---|---|
| Operational | This repo's tests need `npm ci --maxsockets 4` | Policy note, applied automatically after two confirmations |
| Procedural | Decomposition works better when the plan is written before the build | Proposed, benchmarked on `evals/`, then approved |
| Systemic | The review gate misses a class of bug | PR to the engine repo, human review, human merge |

The loop: every run records duration, attempts, exit code, tokens, cost and
verdict. A weekly analysis job clusters failures and proposes changes. A
proposal is promoted only when the `evals/` harness shows no regression and a
measurable gain. Rejected proposals are recorded, so the same idea is not
re-proposed monthly.

Self-modification is bounded: the runtime may open a PR against the engine, and
may never edit `policy.json`, its own unit files, or the permission profiles.
Those paths are deny-listed in the `runner` profile and in the container mount
set.

Immutable record: every change to the engine is a git commit, every promotion
carries the eval numbers and the job ids that motivated it, and the version is
written to `heartbeat`. Rollback is `git revert` plus a timer restart, with no
state migration.

## 15. Observability and control plane

- One JSONL line per tick and per state transition, correlated by job id.
- `mide-runtime status [--json]`: mode, last tick age, active jobs, today's
  spend, failure streak, objectives and their last activity.
- A daily digest written to Mide and pushed to the phone: done, running,
  blocked, spent.
- Alerts, not silence: blocked job, 80% of budget, three consecutive failures,
  no tick for 10 minutes, and no job for 24h while an objective is active.
- Off-box liveness: the runtime writes a heartbeat that an external check
  watches. Uptime Kuma on the same host cannot see a whole-box failure, which
  is already a known open item.

**Control surface v1**: CLI only (`status`, `pause`, `resume`, `jobs`,
`job <id>`, `approve <id>`, `report`), plus the digest and notifications.
A read-only loopback JSON endpoint comes at M1 if the phone needs it, behind
the existing tunnel, bearer token in a `0600` file. No web UI.

## 16. Resource economics and kill switch

| Control | Default |
|---|---|
| Money | 0 USD. Free model tier only; any paid model is off until an objective is granted it |
| Token budget | 2,000,000 per day, 300,000 per job |
| Job budget | 45 minutes wall clock |
| Jobs per day | 20 total, 6 per objective |
| Concurrency | 2 |
| Cooldown | 6h per fingerprint |
| Hard stop | `mide-runtime pause` writes `PAUSE`; tick exits; running units are stopped |

**Model policy.** Runtime jobs run on the free tier the subagents already use
(`opencode-go/subq-savant-1.4-free`), recorded per run beside the agent and
model. The lead's paid model is not used by the runtime. Escalating an
objective to a paid model is a policy field, off by default and set only by the
operator. Free-tier rate limits and availability are external facts
(`research pending`) and the runtime treats 429 and 5xx as transient with
bounded retry, never as a failed verdict, so a quota blip cannot be recorded as
"the work failed".

Because spend is zero, the runaway control is tokens and wall clock, which is
also the real cost here: CPU and IO on a host that serves production. Every
launch is gated on an estimate from historical runs of the same kind, and the
actual is recorded. Usage the run output does not expose is recorded as tokens
with a flag rather than guessed.

Token accounting is inert in M0 because there is no model call: the ledger
records jobs, and `max_tokens_per_job` is validated but not exercised. M1
enforces both when the first agent run lands.

## 17. System design component table

Every row carries a source and date except the free-tier model terms, which is
the one remaining `research pending` and gates M1.

| Component | State | Failure it removes | Failure it introduces | Signal | Owner | Rollback | Source |
|---|---|---|---|---|---|---|---|
| Scheduler: systemd user timer | present | forgotten work | missed or doubled ticks | last-tick age | runtime | stop timer | systemd.timer(5), 2026-12-10 |
| Tick process: Python stdlib | present | a daemon whose crash strands jobs | cold start each tick, ~2 min latency | tick log | runtime | `systemctl --user stop` | local measurement |
| Job store: SQLite WAL | present | no durable queue or state | single-writer contention, corruption risk on bad fs | `busy_timeout` errors, integrity check | runtime | restore from backup | sqlite.org/wal, 2026-12-10 |
| Outbox: SQLite `events` | present | lost events between observe and act | table growth, replay ambiguity | row age, consumer lag | runtime | truncate + replay | local design |
| Executor: transient unit + `opencode run` | present | supervising long jobs by hand | per-job startup cost, version coupling | unit exit code, journal | runtime | stop unit | opencode.ai/docs/cli, 2.4.6 |
| Workspace: git worktree | present | two writers on one tree | disk growth, stale branches | `worktree list` | runtime | prune | local CLI |
| Sandbox: rootless container (L2) | absent until M2 | host file and credential exposure from unattended code | image drift, mount misconfiguration, egress still open | container list, mount audit | runtime | remove container, drop to L1 | docs.docker.com rootless, 2026-12-10 |
| Policy engine: levels, grants, dedupe | present | unbounded autonomy | a wrong ceiling blocks useful work | refusal events | operator | edit `policy.json` | this document |
| Budget ledger | present | runaway tokens and wall clock | estimate error causes an early stop | daily tokens vs cap, job minutes | operator | raise cap | local design |
| Knowledge: mide-memory MCP | present | agents forget context | index drift from markdown | search fallback rate | runtime | rebuild index | existing engine |
| Verifier: deterministic + reviewer agent | present | false completion | extra latency and cost | verdict vs later revert rate | runtime | disable level | review gate ADR |
| Control plane: CLI + digest | present | no visibility | digest becomes noise | operator reads it | operator | stop notifications | this document |
| Notifier: phone push | present | silent failure | alert fatigue | alert count | operator | mute | existing tool |
| Loopback JSON API | absent until M1 | phone needs live state | another authenticated surface | request log | runtime | disable | this document |
| PostgreSQL | absent | SQLite write ceiling | a second stateful system to operate | write rate, DB size | n/a | n/a | upgrade trigger below |
| Redis + BullMQ | absent | cross-host dispatch | license, durability, another daemon | queue depth | n/a | n/a | upgrade trigger below |
| OpenTelemetry + Prometheus | absent | metrics without a query language | an extra scrape loop and a second retention policy, with no published footprint to size it | n/a | n/a | n/a | no official minimum published (2026-12-10) |
| Kubernetes | absent | nothing at this scale | large operational surface | n/a | n/a | n/a | n/a |
| Public API or web UI | absent | nothing yet | auth and exposure surface | n/a | n/a | n/a | n/a |
| GitHub REST/GraphQL | present, external | manual polling of state | rate limits, auth scope | 403/429, remaining header | operator | stop observer | docs.github.com, 2026-12-10 |
| Model provider (free tier) | present, external | paying for every job | rate limits, outage, latency, quality variance | 429/5xx rate, verdict quality | operator | switch model | free-tier terms (research pending) |

**Upgrade triggers, written down so they are not re-litigated every month:**

- PostgreSQL when two or more hosts must share state, or the store exceeds
  5 GiB, or sustained writes exceed 50 per second.
- Redis/BullMQ when more than one worker host exists, or dispatch must be
  sub-second, or volume exceeds 200 jobs per day.
- OTel when there is more than one host or an SLO with a burn-rate alert.
- Container sandbox moves earlier only if L2 is pulled earlier.

## 18. Alternatives considered

**A. The full stack from the proposal (TypeScript, PostgreSQL, Redis + BullMQ,
Compose, OTel, Prometheus).** Rejected for v1. It is a correct shape for a
multi-host product with thousands of jobs a day, not for one operator and tens
of jobs a day on a 16 GiB slice that also runs production traffic. Four new
stateful components (database, cache, queue coordinator, metrics store) each
need backup, restore, upgrade, monitoring and an owner. BullMQ 6 can run on
PostgreSQL, so the queue is a database decision rather than a Redis
requirement, but it is still a queue to operate for tens of jobs a day.
The operator's stated preference is also explicit: filesystem, Git, SQLite and
Python before new infrastructure. This is a scope judgment, not a rejection of
the stack; the upgrade triggers above are the exit path.

**B. Long-lived Python daemon supervising subprocesses.** Rejected. One crash
loses every in-flight job, memory accounting is coarser, and it needs its own
supervisor anyway. systemd already provides restart, cgroup limits and boot
start.

**C. Timer plus transient units plus SQLite (recommended).** Each job gets its
own cgroup, lifecycle and timeout for free. The tick is disposable. The cost is
a 2-minute reaction floor and a cold start per tick.

**D. Cron plus shell scripts.** Rejected. No dedupe, no budget ledger, no state
machine, no recovery classification. This is precisely the class of failure
that produced the 2026-12-10 host incident.

**E. Let the OpenCode server own the lifecycle through plugins.** Rejected for
the core. It couples durable state to the editor's version and makes the queue
disappear on upgrade. The server stays the execution surface only.

## 19. Top three risks

1. **Token and host runaway.** The free tier removes the dollar cost, not the
   load. An agent finds a loop and burns CPU, IO and tokens.
   Mitigation: per-job cgroup caps, `RuntimeMaxSec`, the token estimate gate,
   concurrency 2, `agent-guard` backpressure, and the pause flag.
2. **Secret exposure and prompt injection.** An unattended agent reads a
   hostile issue or PR comment and is talked into exfiltrating a `.env` file.
   Mitigation: L2 only in a container with a minimal mount set, deny-first
   profile, draft PRs only, no merge, transcripts retained for audit. Residual:
   network egress is allowed so the model can be reached, so containment is
   host blast radius, not data loss prevention.
3. **False completion.** The agent reports success on work that does not
   verify. Mitigation: the completion contract, artifacts over claims, an
   independent reviewer pass for L2, and a revert-rate metric that feeds the
   analysis job.

## 20. Security

- Untrusted input: repository content, issues, PR comments, fetched pages and
  model output are data, never instructions. The runtime never executes a
  command found in one.
- Least privilege: no production Docker socket, no sudo, no merge, no deploy,
  no credential change. GitHub uses the existing operator auth; a fine-grained
  token scoped to the named repositories is the M2 target.
- Denied reads in the runner profile: `.env` and variants, private keys,
  `~/.config/gh/hosts.yml`, `~/.opencode/auth.json`, `~/.mide/runtime/token`,
  and the runtime policy and unit files. Enforced at the permission layer and,
  for L2, by the container mount set.
- Audit: one transcript per run, retained 30 days then summarized; every state
  transition in `events`.
- Supply chain: no new packages in the core. The runtime is stdlib Python. The
  L2 container image is pinned by digest.

## 21. Testing

- Unit tests for scoring, dedupe, cooldown, budget arithmetic, the level gate
  and every state transition, including illegal transitions.
- A `fake` job kind that writes a file and exits, to test the loop end to end
  without a model call.
- Failure injection: kill a unit mid-run, exhaust the daily budget, corrupt the
  heartbeat, present a stale lock, run a job that starts a container and
  "forgets" to stop it.
- Host-impact test: run a bounded build under the caps and assert the slice
  stays under swap and load thresholds.
- Promotion tests reuse `evals/`; a proposal without before and after numbers
  is not promotable.
- Deterministic verification before every merge, same gate as the engine.

## 22. Phased delivery, with exit criteria

| Milestone | Scope | Exit criteria |
|---|---|---|
| **M0 Foundation** | tick, store, policy gate, executor, `fake` job, one L0 job, digest, units, pause | 24h unattended, 6+ ticks, 1 job, zero host impact, kill switch proven, recovery from `kill -9` |
| **M1 Observe and propose** | observers (git, gh, health), opportunities, scoring, L1 proposals, loopback status | 5 nights with deduped opportunities, at most 2 false positives per night, 1 proposal the operator acts on |
| **M2 Act in isolation** | container sandbox, L2 jobs on named repos, draft PRs, verification gate, retry policy | 10 L2 jobs, 70%+ produce a verified PR, 0 merges, 0 sensitive reads, 0 orphan containers |
| **M3 Learn** | telemetry analysis, failure clustering, proposals benchmarked on `evals/` | one improvement promoted or rejected with before and after numbers |
| **M4 Expand** | more integrations, L3 grants with approval, cross-project objectives | defined with the operator after M3 data |

Milestones gate on evidence, not dates. M1 does not start until M0's 24h run is
clean, and M2 does not start until the sandbox has its own security review.

## 23. Decisions resolved

1. **Stack shape**: timer plus transient units plus SQLite. Approved 2026-12-10.
2. **Autonomy at v1**: L0 and L1 only until M2. Approved 2026-12-10.
3. **Cost**: zero-dollar runtime on the free model tier, capped by tokens and
   wall clock rather than dollars. Approved 2026-12-10. Because L2 waits for
   M2, the first objective is necessarily the nightly digest (observe and
   propose); a CI-fix objective is an M2 deliverable, not an M1 one.

## 24. Research resolved (2026-12-10)

Sourced from primary docs. These close the `research pending` rows in the
component table.

| Fact | Finding | Source |
|---|---|---|
| Per-job caps on `systemd-run --user` | `MemoryMax` v231+, `MemorySwapMax` v232+, `CPUQuota` v213+, `TasksMax` v227+, `RuntimeMaxSec` v229+; `-p` since v211 | systemd.resource-control(5), systemd-run(1) |
| Delegated controllers | systemd 255 `user@.service` delegates `pids memory cpu`, **not** `io` | user@.service v255 |
| Timeout semantics | `RuntimeMaxSec` terminates via `KillMode=control-group` (TERM then KILL); no effect on `Type=oneshot` | systemd.service(5), systemd.kill(5) |
| Timer behaviour | `AccuracySec` default 1 min; `Persistent=true` only with `OnCalendar`; a running unit is not restarted by its timer | systemd.timer(5) |
| SQLite WAL | Many readers, exactly one writer, same host only; `synchronous=NORMAL` may lose recent commits on power loss | sqlite.org/wal, sqlite.org/pragma |
| OpenCode API | Documented OpenAPI at `/doc`, about 211 routes; **no published stability policy**; V2 is a deliberate breaking change | opencode.ai/docs/server, /docs/migrate-v1 |
| Non-interactive permission | `opencode run` without `--auto` **rejects** `ask` and continues; `--auto` converts ask to once but never overrides `deny` | opencode run source, opencode.ai/docs/permissions |
| GitHub limits | 5,000 REST requests/h authenticated; GraphQL 5,000 points/h; `304` with `Authorization` is free; failed webhooks are not auto-retried | docs.github.com rate limits, webhooks |
| Rootless Docker | cgroup limits need cgroup v2 + systemd; ports below 1024 need `setcap`; overlay2 needs kernel 5.11+; containers likely die with the user manager (inference) | docs.docker.com rootless |
| Redis and BullMQ | Redis 7.4 is RSALv2/SSPLv1; 8+ adds AGPLv3; AOF everysec can lose about 1s; BullMQ 6 supports PostgreSQL as well as Redis | redis.io/legal/licenses, docs.bullmq.io |
| PostgreSQL | `shared_buffers` default 128 MB; no official minimum footprint | postgresql.org/docs/17 |
| PGlite | Single connection, about 3 MB, not the server | pglite.dev |

**Design changes this forced:**

- `IOWeight` removed from the per-job cap set: it is not delegated and would
  fail or be silently ignored.
- `synchronous=FULL` for dispatch, because the store decides whether a unit
  exists.
- A permission rejection is a `blocked` signal, not a success. This closed a
  real hole: a non-interactive run can exit 0 after skipping a denied step.
- User-manager restart is a normal recovery path, not an edge case.
- BullMQ's Redis requirement is gone from the argument for rejecting the heavy
  stack; the volume argument stands on its own.

**Residuals, explicitly unresolved:**

- No published memory footprint for Prometheus or the OTel Collector, and no
  primary source for "logs plus SQLite is enough". The absence of a source is
  the reason to omit them, not a measurement.
- The exact `systemd-run` error without delegation is unverified; the host has
  delegation, so this only matters for a future host.
- Whether rootless containers survive a user-manager restart is inference, not
  documented. Treated as "they die" and reconciled.
- Free-tier model rate limits and usage reporting are not yet sourced. They
  gate M1, not M0.
