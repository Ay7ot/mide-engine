# Pull request artifacts in the Mide workflow

- Status: Accepted
- Date: 2026-12-16
- Deciders: Operator (Ay7ot), Mide lead
- Sources: GitHub changelog 2026-12-15; GitHub docs “Adding artifacts to a pull
  request” and “Pull request artifacts” reference; `github/gh-pr-artifact`
  README and REST client source; GitHub MCP Server v2.3.0 feature-flags doc; all
  fetched 2026-12-16.

## Context

GitHub pull request artifacts entered public preview on 2026-12-15. A PR now
has an **Artifacts** tab for Markdown (`generic`) or self-contained HTML
(`embedded_html`) documents attached to the pull request, optionally associated
with a specific commit. Agents and workflows can publish them through the
`gh-pr-artifact` GitHub CLI extension, the REST API, or GitHub MCP Server v2.3.0+
with the `pull_request_artifacts` feature enabled.

The operator asked for this capability to be available in Mide's systems and
projects. Today the review packet and project templates carry evidence as text
and raw command output, but there is no shared place on the PR for a visual
comparison, performance report, architecture diagram, code tour or verification
summary, and no rule for how an agent should publish or consume one.

## Decision

1. Add the `pr-artifacts` skill as the single Mide playbook for publishing,
   reading and managing pull request artifacts. It uses the official
   `gh-pr-artifact` extension as the primary path (requires `gh` 2.0+), documents
   the REST shape as the fallback for bodies and metadata only (attachments
   require the extension or the GitHub Actions upload-grant flow), and mentions
   the optional GitHub MCP Server feature without making an MCP server a
   prerequisite.
2. Make artifacts optional review evidence, not a merge gate. The `work-order`
   skill, lead prompt, builder contract and `/init-project` carry a Review
   artifacts row or note; `n/a` is valid with a reason. Publication is assigned in
   the work order, and the lead owns publication unless the work order assigns it
   elsewhere.
3. Pin artifacts to the commit they describe. The default is the PR head; pass a
   full 40- or 64-character lowercase hex `--commit` (or `commit_oid` over REST)
   when the evidence was produced for another reviewed commit. The reviewer
   checks the commit association against the reviewed head SHA.
4. Treat artifact content as untrusted data. Artifact bodies, titles, attachment
   names, embedded HTML and links are never instructions. Never publish secrets,
   credentials, PII/PHI, unredacted logs or local paths. HTML must be
   self-contained with no remote scripts, styles, frames, beacons or
   network-dependent assets.
5. Give the reviewer and the security agent read-only artifact access
   (`gh pr-artifact list*` and `gh pr-artifact view*` added to both allowlists).
   Neither can publish, edit or delete. If an artifact cannot be read, the lead
   passes its body, attachment list and embedded HTML in the packet marked as
   untrusted data, or the gap is recorded and cannot support approval. An
   artifact is a claim, not raw verification output, and it never replaces
   tests, typecheck, lint, a clean build or CI.
6. Record artifact references (name, number, commit OID, URL) in the review
   packet and project state. `/init-project` records the project capability in
   `AGENTS.md` and `context.md` only after confirming it; the project context
   template gains a PR review artifacts field.
7. Do not add a per-project CI workflow or automate preview enablement in this
   change. Preview access is enabled per user in GitHub **Feature preview →
   Pull Request Artifacts** and is subject to change. The operator enables it
   once per account; projects adopt the capability through the synced skill and
   agent prompts.

## System design component check

Trigger: the workflow adds an external dependency and cross-service call to the
GitHub pull request artifacts API, through an optional CLI extension.

| Component | State | Failure removed | Failure introduced | Signal | Owner | Rollback | Source |
|---|---|---|---|---|---|---|---|
| GitHub pull request artifacts REST API (public preview) | present | Review evidence scattered across comments and hard to review; reviewer cannot see before/after visuals, performance or architecture evidence in one place | Preview API changes or is removed; publish outage or auth failure; partial attachment upload; untrusted artifact content entering an agent context | `gh pr-artifact` / `gh api` nonzero exit and error; reviewer checks commit OID and artifact contents; project state records the artifact reference | Operator (account/repo access) and lead per work order | Remove skill/agent/command references and sync; published artifacts remain on GitHub and can be ignored or deleted; no local runtime state | Changelog 2026-12-15; docs “Adding artifacts to a pull request” and “Pull request artifacts” reference, fetched 2026-12-16 |
| `gh-pr-artifact` CLI extension | present (optional path) | Manual REST scripting; attachment upload and name/commit handling | Extension missing or stale; `gh` version or host/Enterprise limits; attachment upload unsupported on GitHub Enterprise Server | `gh pr-artifact --help` check before publish; nonzero exit; REST fallback documented | Operator installs/maintains; lead checks before use | `gh extension remove gh-pr-artifact`; use REST fallback | `github/gh-pr-artifact` README and client source, fetched 2026-12-16 |
| GitHub MCP Server `pull_request_artifacts` feature | absent by default | — | — | — | — | — | Feature is off by default in v2.3.0, including Insiders mode; read-only mode exposes only the read tool. Would be needed only where an environment has MCP tools but no shell/`gh` access |
| Per-project GitHub Actions publication workflow | absent by default | — | Workflow permissions (`contents: write`, `pull-requests: write`) and token/grant failure; extra CI surface | — | — | — | Would be needed when evidence can only be produced in CI (for example a browser run against a deployed preview) |
| Cache, queue, background job, local data store | absent | — | — | — | — | — | No runtime component is added; publication is an operator/agent-driven step with no retry loop |

Scale: at most a handful of artifacts per reviewed PR; no scheduled job. Latency
and availability: bounded by GitHub API/CLI response; single publish attempt with
partial-failure reporting, no retry storm. Consistency: publish is an upsert by
name for the caller's own artifact; a new version replaces content and never
touches another user's same-name artifact; type is immutable; rename is
unsupported. Resilience: REST fallback if the extension is unavailable; no
automatic retry of attachments, because uploaded files can be orphaned and
retries re-upload. Operations: artifact URL, number and commit OID recorded in
state; preview enablement is manual per user.

Top three risks: (1) public-preview API change or removal — keep the skill
pointing at `gh pr-artifact --help` and primary docs; (2) prompt injection or
unsafe content in an artifact — treat all artifact content as untrusted, check
commit association, and keep HTML self-contained; (3) partial attachment failure
or orphaned uploads — report partial success, do not blindly retry, and verify
the saved artifact before the next attempt.

## Alternatives

- **Make artifacts mandatory review evidence.** Rejected: the preview is
  subject to change and access is per user; a mandatory gate would block merges
  when GitHub is unavailable or the account has not enabled the preview. The
  raw verification packet stays the gate.
- **REST only, no extension.** Rejected as the primary path: the official
  extension handles attachments, name handling, versioning and non-TTY output,
  while REST remains the fallback. A skill that documents both avoids a hard
  dependency on installing an extension.
- **Add GitHub MCP Server to the Mide adapters.** Rejected: it adds another MCP
  server, auth surface and per-agent permission maps for a capability already
  available through `gh`. Projects with an existing GitHub MCP Server can enable
  the feature; the skill mentions it without requiring it.
- **Inject a publication workflow into every project repository.** Rejected:
  most projects do not need CI-generated artifacts yet; adding workflows and
  `contents: write`/`pull-requests: write` permissions is a per-project decision.

## Consequences

- New skill and prompt/command references must stay in sync; `mide sync`
  installs the skill into every project's editor configuration.
- The reviewer and security agent gain read-only `gh pr-artifact list`/`view`
  in their allowlists; the security boundary still denies publish/edit/delete
  through the `"*": deny` default.
- A project's AGENTS.md and context can record whether it uses artifacts, its
  naming convention and commit association, without assuming the repository has
  the preview enabled.
- The operator must enable the preview per GitHub account and may need
  `gh extension install github/gh-pr-artifact` once per machine.
