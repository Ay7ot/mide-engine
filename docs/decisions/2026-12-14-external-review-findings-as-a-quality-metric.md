# External review findings are the review gate's quality metric

Date: 2026-12-14
Status: accepted, operator-requested 2026-12-14
Relates to: `2026-11-06-mandatory-review-gate-and-reviewer-verification.md`,
`2026-11-13-semantic-review-contract.md`

## Context

The 2026-11-13 ADR set the target in prose: "no new semantic finding on a
reviewed PR". It carried no baseline and no measurement method, so the claim that
the gate works rested on the reviewer's own coverage table. On 2026-12-14 the
operator noticed that the class of bug Vercel's review agent used to raise on the
PR is now caught before the push, and asked what changed and where we were.

The record is unambiguous. On 2026-11-06, `TRIM-FITT-COMMAND-CENTER/trimfitt-partner-docs`
merged five PRs in one evening and the Vercel review agent (`vercel[bot]`) raised
five findings on three of them:

| UTC | PR | Files | Finding |
|---|---|---|---|
| 17:48 | #7 | 7 (+464/-17) | `PatientCreateRequest` accepts neither email nor phone, so schema-based clients accept requests that violate the documented create contract |
| 17:48 | #7 | | The patient error table documents `unknown_key`, but the shared contract and the OpenAPI enum use `unauthorized` |
| 17:48 | #7 | | The new sandbox patient-write status contradicts the homepage, the intro docs and the sandbox page copy |
| 20:49 | #9 | 2 | The quickstart asks for a sandbox key but calls the production host |
| 21:46 | #11 | 8 | Every docs page inherits the homepage canonical |

That same evening, at 21:26Z, PR #14 merged the mandatory review gate. It was the
right instinct and the wrong shape: it added the packet, the reviewer verification
allowlist and the cross-boundary pass, and the brief still covered behaviour
preservation, money and safety, contract tests, mobile, accessibility and tokens.
None of the five findings is in those categories. On 2026-11-14, PR #15 added the
seven-row semantic contract, and the five findings map onto it row for row:

- `unknown_key` against `unauthorized` — **state matrix**
- neither email nor phone — **optional-field matrix**
- contradicting sandbox copy — **copy map**
- sandbox key against the production host — **data provenance**
- inherited canonical on every page — **copy truth across surfaces**

The gate had been reviewing what the work asked for. It now reviews what the
product promises.

## Decision

1. The gate's quality metric is **external semantic findings per reviewed PR**.
   The external reader is the Vercel review agent, kept enabled as a free recall
   check, never as a gate.
2. The baseline is the 2026-11-06 window above: five findings across five PRs.
   The measurement after the semantic contract is `trimfitt-partner-docs`
   #12 through #16 (2026-11-17 to 2026-11-28), which merged with **zero** external
   findings, including #15, a cross-surface sync of the partner docs against the
   clinical core.
3. A new external finding is a contract gap. It becomes a row in the work order
   and a regression test, and it is recorded in project state with the PR, the
   head SHA and the finding text.
4. The metric is recorded at each merge-gate close in project state. There is no
   dashboard and no automated collection yet; the collection method is the
   read-only scan in the Validation section.
5. Findings on work that did not pass through the gate do not count against it.
   Dependency bumps, another editor's branches and direct pushes are outside the
   contract, and their findings are reported separately.

## Alternatives considered

- **Leave the target as prose in the 2026-11-13 ADR.** Rejected. A target with no
  baseline cannot be met or refuted, and the operator had to reconstruct this
  timeline by hand.
- **Automate the scan now.** Deferred. It needs a GitHub token scope and a polled
  job for a metric that a manual read answers in a minute at the current volume.
  Revisit when reviewed PRs per week make the manual read unreliable.
- **Treat Vercel agent silence as proof.** Rejected. Silence on a small doc PR is
  weak evidence. The metric counts findings, not approvals, and a quiet PR only
  carries weight when it touched a semantic surface.
- **Make the external agent a required check.** Rejected. It runs post-push,
  outside our control, and it reviews after the code is written. It is a second
  reader and a recall check.

## Consequences

- The review claim becomes falsifiable: five findings on 2026-11-06, zero across
  the five PRs that followed the contract.
- The cost moves earlier, which is the point. The 2026-11-06 findings were fixed
  after the PR was open, in the operator's evening.
- Each external finding now creates durable work (a contract row and a test)
  instead of a one-off edit.
- The metric is honest about scope: it says nothing about findings on out-of-gate
  work, and that work still reaches the external agent first.

## Validation

- Source: `TRIM-FITT-COMMAND-CENTER/trimfitt-partner-docs` PRs #1 through #16, via
  the GitHub reviews and review-comments API (`pulls/<n>/reviews`,
  `pulls/<n>/comments`, author `vercel[bot]`).
- Group scan: every repository under `Ay7ot`, `trim-hub` and
  `TRIM-FITT-COMMAND-CENTER` with a push since 2026-09-01, ten most recent PRs
  each, reviews filtered to `vercel` and `coderabbit`. The only external reviews
  found are the three partner-docs PRs above and three
  `trimfitt-marketing-dashboard` PRs in August 2026.
- Recorded in the `mide` project state on 2026-12-14.

## Residual risk

- Five PRs is a small sample and #12 through #16 are smaller than #7. The result
  is a direction, not a rate.
- The external agent's recall is not constant across PR size, and a quiet PR may
  reflect its context window rather than ours.
- The metric depends on a manual scan, so it can drift between sessions.
- Nothing here changes the 2026-11-06 and 2026-11-13 residuals: the reviewer can
  still miss a bug that needs production state, and the shell allowlist is a
  guardrail, not a sandbox.
