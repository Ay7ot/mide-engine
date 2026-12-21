---
name: product-ui-design
description: Design production product UIs for dashboards, admin consoles and mobile apps: pick a visual style from a taxonomy, then tokens, layout, components and states. Use when designing or reviewing a product surface or app. Not for landing pages, single components, full accessibility audits or foundations.
metadata:
  audience: builder, reviewer, architect
---
# Product UI Design

Production design for product surfaces: dashboards, admin consoles, analytics
tools, mobile apps and multi-step product flows. This skill orchestrates the
others. `design-canon` is the floor, `references/style-selector.md` picks the
visual direction, `references/dashboards.md` and `references/mobile.md` own the
surface patterns, and the companion skills own their mechanics.

## When to use
- Designing a new dashboard, admin console, product app, mobile screen or
  multi-step flow.
- Redesigning an existing product surface, or choosing a visual direction for a
  product.
- Defining a product's base tokens, layout shell, component inventory and states.
- Not for: landing pages, marketing sites or portfolios (`design-taste-frontend`,
  `frontend-design`), one component's structure (`sidebar-design`, `shadcn`),
  charts alone (`dataviz`), token plumbing (`tailwind-design-system`),
  foundations (`design-canon`) or a full accessibility audit (`wcag-accessibility`).

## Precedence
1. Existing product tokens, `DESIGN.md` and the project's design system win.
2. `design-canon` is the floor. Companion mechanics own their domain
   (`better-layout`, `better-typography`, `better-colors`, `better-ui`,
   `better-accessibility`, `animate`, `dataviz`, `apple-design`, `impeccable`,
   `shadcn`).
3. Product style direction comes next: the chosen style family and, when one
   matches, a style skill (`high-end-visual-design`, `minimalist-ui`,
   `frontend-design`) may supply palette, type and geometry. Their landing-page
   rules (hero and section rhythm, scroll reveals, long transition timings,
   editorial borders) do not apply to product surfaces.
4. This skill's defaults decide what remains.
The floor and companion mechanics outrank style; no style overrides
`design-canon`, `animate`, `better-accessibility` or project tokens.

## The design sequence
1. **Read the brief.** Product job, primary user and session length; data
   density; trust and consequence (money, health, legal); platform (desktop
   dashboard, mobile app, both); constraints (brand, regulated, offline,
   accessibility, existing system); what success means. Use an existing
   `DESIGN.md` or write a five-line brief before touching UI.
2. **Pick the surface and archetype.** Choose the dashboard type from
   `references/dashboards.md` or the mobile pattern from `references/mobile.md`.
   One primary job per screen. Fix the shell, primary canvas and secondary
   surfaces before styling.
3. **Pick the style.** Work through `references/style-selector.md`: constraints
   first, then one primary style family and at most one accent. State the
   direction in one line ("Reading this as: ... for ... users, style family ...,
   density ..., because ..."). A style that fights data, trust or legibility is
   out. Use a matching style skill for palette, type and geometry direction
   only; its landing-page rules do not carry over. Never stack two structural
   families.
4. **Set tokens.** Colour roles (surface, text, border, accent, status) in light
   and dark from OKLCH; type scale by role with a body size that survives long
   sessions; spacing unit and density mode; radius; elevation; motion tokens;
   z-index scale. Existing tokens win. Record additions in `DESIGN.md` or the
   project theme (`tailwind-design-system`, `create-design-md`).
5. **Compose the layout.** Grid, shell (navigation/sidebar/header), content
   width, summary strip, primary canvas, secondary panels and detail surfaces.
   Cover wide, medium, narrow and touch widths. Respect the density mode; never
   fill space just because it is empty.
6. **Build components and states.** Inventory existing components first. Every
   component covers default, hover/focus where relevant, active/selected,
   disabled, loading, empty, error and stale/partial where data exists. Data
   tables, filters, forms, drawers/sheets, toasts and confirmations follow the
   surface reference. Reuse `shadcn` or the project library; no parallel kit.
7. **Reach the production bar.** Real content and edge volumes; responsive at
   375, 768, 1024 and 1440 (plus tablet and landscape for mobile); light and
   dark; keyboard and touch; long translated text, RTL, zoom and dynamic type;
   reduced motion; slow, offline, empty, error and permission-denied states;
   permissions and destructive safeguards; no layout shift; visual QA at three
   viewports with real data; handoff notes in `DESIGN.md`.

## Production bar
- One primary action per screen; hierarchy through layout, weight and space
  before colour.
- Density is deliberate: compact for operators who live in the tool,
  comfortable for occasional users; never dense by accident.
- Every number has a unit, source, period and freshness signal; stale, partial
  and empty data say so instead of showing a plausible value.
- Tables and lists keep sort, filter and selection state; active filters show
  as chips with a clear-all; the URL holds view state; saved views where the
  work repeats.
- Loading uses skeletons matching the final layout; errors say what failed,
  what to do and preserve input; destructive actions are undoable or confirmed;
  async buttons disable with progress.
- Mobile navigation follows platform convention (tab bar, stack, sheet) with
  thumb-reachable primary actions; nothing hover-only; safe areas and keyboards
  handled.
- No style overrides the floor: 4.5:1 and 3:1 contrast, visible focus, 24px
  minimum and 44px touch targets (`better-accessibility`), never colour alone,
  reduced motion, semantic HTML and accessible names.

## Surface references
| File | Use for |
|---|---|
| `references/style-selector.md` | choose a style family for the brief, with token fingerprints and anti-fit |
| `references/dashboards.md` | dashboard archetypes, admin shells, KPI strips, tables, filters, data states, mobile adaptation |
| `references/mobile.md` | navigation, touch, sheets, forms, offline, PWA, platform differences |

## Review output
For a product UI review, return one table with Severity, Location, Before,
After, Rule/Style and Why. HIGH blocks the primary job, hides data or breaks
accessibility; MEDIUM harms hierarchy, density, states or responsiveness; LOW is
polish. Name the style family and surface archetype, list the states and
viewports checked, and give Block / Needs changes / Approve.

## Checklist
- [ ] Brief, surface archetype and one-line style direction stated
- [ ] Existing tokens and design system respected; new tokens recorded
- [ ] Colour roles, type scale, spacing/density, radius, elevation, motion and z-index defined in light and dark
- [ ] Layout shell and hierarchy verified at 375, 768, 1024 and 1440
- [ ] Components and states covered; tables, filters, forms and feedback per surface reference
- [ ] Mobile conventions, touch targets, safe areas and keyboards handled
- [ ] Production bar met: real content, edge volumes, permissions, errors, offline/stale, i18n/RTL, reduced motion
- [ ] Visual QA at three viewports with real data
