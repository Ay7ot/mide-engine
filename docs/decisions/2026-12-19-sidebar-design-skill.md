# Sidebar design skill from a showcase study

- Status: Accepted
- Date: 2026-12-19
- Deciders: Mide lead
- Source: Dobroslav Radosavljevic, "Sidebar design", X, 18 Dec 2026,
  https://x.com/dobroslav_dev/status/2133953775572595088 ; Gelatin UI,
  https://gelatinui.com (both fetched 2026-12-19).

## Context

The operator shared a ten-image sidebar design showcase. The mockups show
sidebars as daily-driver surfaces: brand and workspace controls, a primary
action, navigation with counts, a contextual section such as an active tree or
pinned workflows, compact live widgets, and an account footer. They also show
two-column icon-rail layouts, dark/light palettes, dense status feedback and
consistent row and section treatment.

Mide had layout (`better-layout`), polish (`better-ui`), component registry
(`shadcn`) and design-direction skills, but no playbook for the sidebar as a
product surface or for reviewing its density, states and collapse behavior.

## Decision

1. Add a `sidebar-design` skill: role choice (navigation, workspace/context or
   command center), anatomy top to bottom, row, selected, density, live-data,
   responsive, semantic and state rules, review format and checklist.
2. Add `skills/sidebar-design/references/patterns.md`: the recurring patterns,
   an attributed study of the ten examples, and a translation guide.
3. Cross-reference from `better-layout`, `better-ui` and `shadcn`, and add the
   catalogue row in `docs/skills.md`. Do not pin a component library, copy the
   screenshots, or add runtime dependencies.

## System design component check

Trigger: none. No runtime component, dependency, cache, queue, background job,
data store, public API or cross-service call is added. The change is design
guidance and documentation. System design pass: n/a.

## Alternatives

- **Fold into `better-layout`.** Rejected: layout rules govern grouping and
  breakpoints; sidebar role selection, context blocks, live status, row actions
  and state handling need their own trigger and checklist.
- **Adopt Gelatin UI as a dependency.** Rejected: the post promotes Gelatin UI,
  a third-party component library (see https://gelatinui.com); the library
  choice and its licence are a per-project decision. These patterns are
  library-neutral.
- **Copy the ten mockups into the repo.** Rejected: third-party images and
  showcase framing; the summary and attribution are enough.

## Risks

- Command-center sidebars become crowded. The skill caps one primary action,
  one context block and one live widget, and says to cut what does not help
  navigation.
- Showcase mockups are not production-tested. The reference tells agents to
  replace fake data, keep states honest and preserve project tokens.
- Design guidance can drift from accessibility rules. The checklist defers to
  `better-accessibility` for hit areas (24px minimum, 44px in touch contexts),
  and requires semantic nav, focus, `aria-current` and state coverage.
- Dark mode and dense status colors can fail contrast. The skill points at
  project tokens and companion accessibility/UI skills.
