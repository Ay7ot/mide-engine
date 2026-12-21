# Product UI design skill for dashboards, mobile and style selection

- Status: Accepted
- Date: 2026-12-21
- Deciders: Mide lead
- Source: product design gap identified after the design-canon adoption; research
  from primary design-system docs persisted in Mide memory (project `mide`,
  2026-12-21); source URLs are cited in the reference files.

## Context

The design-canon skill covers foundations, and the repo has many companions
(layout, typography, colour, UI detail, accessibility, motion, dataviz,
sidebar-design, shadcn, Tailwind tokens, design-taste-frontend, high-end,
minimalist, impeccable, ui-ux-pro-max). None of them owns the production
product-surface workflow: choosing a dashboard or mobile archetype, picking a
visual style from a broad taxonomy for the brief, and taking a product surface
from brief to tokens, layout, components, states and handoff. `design-taste-
frontend` explicitly excludes dashboards and data tables; `ui-ux-pro-max` says
it covers 50+ styles but ships only a 79-line rules summary.

## Decision

1. Add `product-ui-design`: a seven-step sequence (brief, surface archetype,
   style choice, tokens, layout, components and states, production bar) with
   precedence rules, surface reference table, review output and checklist.
2. Add three references:
   - `references/style-selector.md`: constraints-first selection, fit by product
     type, 27 style families across product baselines and expressive/brand led,
     token fingerprints, anti-fit and a one-line direction template.
   - `references/dashboards.md`: five archetypes (operational monitor,
     analytical explorer, admin/CRUD, reporting, command center), shell anatomy,
     density, tables, filters and time, data truth states, charts, permissions,
     mobile adaptation and checklist.
   - `references/mobile.md`: platform choice, navigation, touch and safe areas,
     lists, forms, feedback/offline/PWA, performance, accessibility and
     checklist.
3. Wire it into the product path: builder, lead and reviewer load it for
   product surfaces; 12 design skills cross-reference it; `docs/skills.md` lists
   the row; tests cover the files, fields, wiring and installation in OpenCode
   and Claude.
4. Keep the skill style-agnostic: project tokens and design system win, style
   skills execute when one fits, companion skills own mechanics, and
   `design-canon` stays the floor. No runtime, dependency or product code change.

## System design component check

Trigger: none. No runtime component, dependency, cache, queue, background job,
data store, public API or cross-service call is added. The change is skill
guidance, agent procedure, documentation and tests. System design pass: n/a.

## Alternatives

- **Extend `ui-ux-pro-max` with a style database.** Rejected: its job is a
  priority-ordered rule catalogue; a style taxonomy, product workflow and
  dashboard/mobile references need their own trigger.
- **Split into dashboard-ui, mobile-ui and style-selector skills.** Rejected:
  one product-surface trigger avoids four competing skills and keeps the brief
  to style to tokens sequence in one place; the three references hold depth.
- **Fold style choice into `design-canon`.** Rejected: the canon is the
  style-agnostic floor; putting fashions there would make it fight project
  identity and drift over time.

## Risks

- Style taxonomy can date. Families are descriptive, anti-fit is explicit and
  the skill prefers a calm baseline with one distinctive trait.
- Numeric rules can conflict with companions. Precedence is explicit: project
  tokens win, then the `design-canon` floor and companion mechanics, then the
  product style direction, then this skill's defaults; landing-page rules in
  style skills do not carry over to product surfaces.
- A broad trigger could load it for marketing pages. The description scopes it
  to product surfaces, dashboards, admin and mobile, and routes landing pages
  elsewhere.
- Coverage can drift from platform docs. References cite primary sources with
  dates and name the platform conventions they rely on.
