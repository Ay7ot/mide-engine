# ADR: M1 observers and the opportunity backlog

- Status: Accepted
- Date: 2026-12-10
- Deciders: Operator, Mide lead
- Builds on: `docs/design/autonomous-runtime.md`, ADR
  `2026-12-10-autonomous-runtime-m0.md`

## Context

M0 can run a job and record a verdict, but it has nothing to notice. The
operator still has to know that CI is red or a PR is stuck. M1 adds the
observation half: watch the repositories the objectives already name, turn what
it sees into a backlog of opportunities, and put the important ones at the top
of the digest.

The design constraint from the spec is explicit: do not build an expensive
notification system. Observation must be cheap, deterministic and quiet.

## Decision

1. **Deterministic observers, no model.** Git is polled every 2 minutes per
   repository; GitHub every 15 minutes through the authenticated `gh` CLI.
   Rules produce findings; there is no LLM in the observation path.
2. **An opportunity is not a job.** M1 records and ranks opportunities. It
   does not create work from them. That is M2, behind the level gate.
3. **Fingerprints, dedupe and resolve.** Every finding has a stable fingerprint
   (repo plus sha, PR number, or a hash of the dirty tree). A repeat updates
   `last_seen`; a dismissed fingerprint stays dismissed until the condition
   changes; an open opportunity not seen for six hours is resolved.
4. **Fixed scoring.** `impact * urgency * confidence / cost`, with the weights
   in the M1 plan. The digest groups by repository and kind, so fifteen
   conflicting PRs are one line with a count, not fifteen lines.
5. **Failure is an event.** A missing, unauthenticated or erroring `gh` records
   an `observer.error` event and appears in the digest. It never fails the tick
   or blocks a job.
6. **Additive schema v2.** `opportunities` and `observer_state` are new tables;
   a v1 store migrates in place on the next init. A newer version is refused.

## Alternatives

- **LLM triage of every observation.** Rejected: cost and nondeterminism for a
  decision a five-line rule makes, and it would put a model in the path that
  runs every two minutes.
- **GitHub webhooks.** Rejected for now: needs a public endpoint and a secret,
  GitHub does not automatically redeliver failures, and polling two repositories
  every 15 minutes is about 800 calls a day against a 5,000 per hour limit.
- **A GitHub App.** Rejected: token lifecycle and installation for a solo
  operator when `gh` is already authenticated as the user.
- **No dedupe or resolve.** Rejected: the first live run produced 38 findings
  for two repositories; without grouping and dismissal the digest is noise.

## Consequences

- The first live run found 15 conflicting PRs (oldest 37 days) and 23 PRs
  waiting for review (oldest 39 days) in one repository. That is the signal the
  operator wanted, and it validates the grouping decision.
- `gh` authentication is now a dependency of the digest. Expiry is visible but
  not fatal.
- Observation is up to 15 minutes stale for GitHub. Acceptable for review and
  CI state.
- Opportunities are advisory. Nothing is executed from them until M2, which
  needs the container sandbox and the L2 gate.
- The store schema is now versioned and migrated. Future changes must stay
  additive or ship a migration.

## System design summary

| Component | Removes | Introduces | Signal | Rollback |
|---|---|---|---|---|
| `gh` CLI | reading GitHub by hand | auth expiry, rate limits, latency | `observer.error` events, digest line | disable the GitHub observer |
| `opportunities` table | no backlog of noticed work | stale rows, growth | open count, resolve age | drop and rebuild from observations |
| Observer intervals | a poll storm | up to 15 min staleness | `observer_state.last_run` | lower the interval |

Top risks: a noisy rule trains the operator to ignore the digest (grouping and
dismiss are the control); `gh` expiry blinds GitHub silently (surfaced in the
digest); a slow `gh` call delays a tick (15s per call, 90s observation budget).

## Verification

65 runtime tests, the full engine suite, and a live `observe --force` on the two
configured repositories in 5.6 seconds with no observer errors.
