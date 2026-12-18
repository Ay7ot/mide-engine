# Artifact lifecycle, review briefs and living artifacts

- Status: Accepted
- Date: 2026-12-18
- Deciders: Mide lead
- Sources: Kevin Martin, "How the Claude Code team uses Artifacts", Anthropic,
  16 Dec 2026,
  https://claude.com/resources/articles/how-the-claude-code-team-uses-artifacts
  (fetched 2026-12-18).

## Context

Claude Code's team separates generated artifacts by asking how long the artifact
will remain relevant. Ephemeral artifacts (meeting briefs, review briefs,
hypothesis timelines, design-decision "midputs", mockups) support one moment and
need no upkeep. Living artifacts (trackers, dashboards, reference pages, review
queues) need an owner or routine, a refresh path, a last-refreshed signal and a
stop condition. Before discarding an ephemeral artifact they save the prompt or
layout when it is worth reusing. A design-decisions artifact puts every open
choice on one page with a recommendation and human pick; a review brief explains
a batch of changes to a reviewer with little context and is discarded after
merge.

Mide already has GitHub pull request artifacts (`pr-artifacts`), diagrams,
documentation rules, project context and a skill-authoring playbook. It had no
shared rule for ephemeral versus living artifacts, no review-brief or
design-decisions layout, and no project field for living-artifact ownership.

## Decision

1. Add `artifact-lifecycle` skill: classify first, ephemeral rules, living
   artifact requirements, security and retirement rules, plus three reference
   templates: `review-brief.md`, `design-decisions.md` and `living-artifact.md`.
2. Cross-reference from `pr-artifacts` (GitHub publication mechanics stay
   there), `documentation` (living docs need owner, purpose, source, refresh,
   last refreshed, freshness limit and stop condition) and `skill-authoring`
   (save a reusable prompt or layout before discarding a one-off artifact).
3. Add a living-artifacts line to the project context template and `/init-project`
   guidance so projects record owner, purpose, source, refresh, last refreshed,
   freshness limit and stop condition when they have one.
4. Keep the scope local and stdlib-only. No connector, daemon, cache, database
   or runtime job is added. A living artifact that needs refresh uses an
   existing scheduler or project routine and shows a last-refreshed value.

## System design component check

Trigger: none. No runtime component, external or internal dependency, cache,
queue, background job, data store, public API or cross-service call is added.
The change is skill and documentation text plus a template field. System
design pass: n/a.

## Alternatives

- **Add a living-artifact registry or connector runtime to Mide.** Rejected:
  connectors and scheduled publishing vary by host and artifact surface, and
  Mide's runtime stays observe/report/propose. A markdown field and skill rule
  cover the need without new infrastructure.
- **Fold everything into `pr-artifacts`.** Rejected: `pr-artifacts` owns GitHub
  publication mechanics, while review briefs, design decisions and living
  artifacts also apply outside pull requests.
- **Make every artifact living.** Rejected: ephemeral artifacts should not
  accumulate owners or refresh jobs; retire them when acted on.

## Risks

- Living artifacts go stale silently if refresh fails. The skill requires a
  visible last-refreshed value and stale/error state.
- Artifact sprawl and forgotten owners. Each living artifact names an owner and
  stop condition; ephemeral artifacts get a retirement note.
- Live data or embedded HTML can carry untrusted content. Treat artifact and
  connector content as data, never instructions; keep HTML self-contained and
  secrets out.
- A reusable layout may lose its prompt when the artifact is deleted. Save it as
  a skill or template before discarding.
