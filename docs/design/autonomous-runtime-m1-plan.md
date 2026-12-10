# Autonomous Runtime, M1 Plan: Observe and Propose

Status: implemented on `feat/runtime-m1`, pending review. Parent spec:
[`autonomous-runtime.md`](autonomous-runtime.md). M0 is merged at `8826297`.

## Goal

Let the runtime notice things and tell the operator, without touching a
repository. M1 adds observers, an opportunity backlog, deterministic scoring,
and a digest section that leads with what needs attention. Still L1 only: it
writes reports and records, never code.

## In scope

- Schema v2: `opportunities` and `observer_state`, additive migration.
- Git observer: dirty tree, behind upstream, detached head.
- GitHub observer through the `gh` CLI: failing CI on the default branch, PR
  waiting for review, PR with conflicts.
- Deterministic rules, fingerprints, dedupe, cooldown and auto-resolve.
  Cooldown is stored for M2 admission; M1 creates no jobs.
- Digest "Needs attention" section, sorted by score.
- `mide runtime observe` and `mide runtime dismiss <id>`.
- Pause race fix: `launch` refuses when the pause flag exists.

## Out of scope

Model calls, the `runner` agent, jobs created from opportunities, the container
sandbox, a web UI, HTTP API, notifications beyond the digest, grants and
cooldowns on autonomy levels.

## Rules

| Kind | Condition | Fingerprint | Impact | Urgency | Confidence | Cost |
|---|---|---|---|---|---|---|
| `ci-red` | latest completed run on the default branch is a failure | `ci-red:<repo>:<sha>` | 4 | 4 | 0.9 | 1 |
| `pr-conflict` | open PR is `CONFLICTING` | `pr-conflict:<repo>:<number>` | 3 | 3 | 0.9 | 1 |
| `pr-waiting` | open non-draft PR needs review and is older than 24h | `pr-waiting:<repo>:<number>` | 2 | 2 | 0.9 | 1 |
| `behind-remote` | branch is behind its upstream | `behind:<repo>:<branch>` | 2 | 2 | 1.0 | 1 |
| `detached-head` | the checkout is on a detached HEAD | `detached:<repo>` | 1 | 1 | 1.0 | 1 |
| `dirty-tree` | uncommitted changes in the checkout | `dirty:<repo>:<hash>` | 1 | 1 | 1.0 | 1 |

`score = impact * urgency * confidence / max(cost, 1)`.

## Data model

```
opportunities(
  id, objective, repo, kind, fingerprint UNIQUE, title, detail,
  score, state, first_seen, last_seen, cooldown_until
)
observer_state(source PRIMARY KEY, last_run)
```

State is `open`, `dismissed` or `resolved`. A dismissed fingerprint stays
dismissed until the underlying condition changes (new sha, new PR number, new
dirty hash). An open opportunity not seen for 6h is resolved.

## Time and intervals

- Git observer: every 2 minutes per repo (cheap, local).
- GitHub observer: every 15 minutes per repo, so about 800 calls a day for two
  repos, far below the 5,000 per hour limit.
- `mide runtime observe --force` bypasses the interval for one run.
- The tick runs due observers before scheduling; an observer failure is an
  event, not a tick failure.

## System design block

| Component | Removes | Introduces | Signal | Owner | Rollback | Source |
|---|---|---|---|---|---|---|
| `gh` CLI (external) | reading GitHub by hand | auth expiry, rate limits, latency in the tick | `observer.error` events, digest health line | runtime | disable the GitHub observer | docs.github.com rate limits, 2026-12-10 |
| SQLite `opportunities` | no backlog of noticed work | table growth, stale rows | open count, resolve age | runtime | drop and rebuild from observations | local design |
| Observer intervals | a poll storm | up to 15 min staleness | `observer_state.last_run` | runtime | lower the interval | local design |

Top risks: a noisy rule trains the operator to ignore the digest (mitigate with
scoring and dismiss); `gh` auth expiry silently blinds GitHub (surface it in the
digest); a slow `gh` call delays a tick (15s per call, 90s observation budget).

## Acceptance

1. A v1 store migrates to v2 in place, idempotently; a newer version is refused.
2. Two identical observations produce one opportunity with a newer `last_seen`.
3. A dismissed opportunity stays dismissed; a new sha or PR number reopens it.
4. An unseen open opportunity resolves after 6h.
5. The interval is respected; `--force` runs anyway.
6. `gh` missing, unauthenticated or erroring records an event and the tick still
   schedules.
7. The digest lists open opportunities by score with repo and age.
8. With `PAUSE` present, `executor.launch` refuses and leaves the job queued.
9. No model call and no network beyond `gh`.

## Tasks

| ID | Task | Depends on |
|---|---|---|
| T1 | Schema v2 and additive migration | none |
| T2 | Opportunity and observer-state store methods | T1 |
| T3 | Git observer | T2 |
| T4 | GitHub observer with timeouts and error events | T2 |
| T5 | Tick integration with intervals | T3, T4 |
| T6 | Digest and status | T2 |
| T7 | `observe` and `dismiss` commands | T2 |
| T8 | Pause race fix in `launch` | none |
| T9 | Tests for every acceptance row | T1..T8 |
| T10 | README, runbook, spec status | T1..T9 |

## Verification

`python3 tests/test_runtime.py`, the full engine suite, and a live
`mide runtime observe` on the two configured repos. Reviewer and security
review before merge, because this adds an external dependency and a table.
