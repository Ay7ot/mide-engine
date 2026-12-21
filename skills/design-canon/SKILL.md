---
name: design-canon
description: Foundational design canon for web UI: grids, type, colour, information design, affordances, interaction and craft, from 24 classic sources. Use when setting or reviewing a base design, page or defaults. Not for one component's structure, accessibility audits, copy or backend.
metadata:
  audience: builder, reviewer, architect
---
# Design Canon

The enduring rules behind interface decisions, from the 24 sources in the
references below. Load this before creating or changing a **base design** (the
default grid, type scale, colour roles, spacing rhythm, components and states
a product inherits) or when a design choice needs its reason. Then apply the
narrower skill that owns the detail.

## When to use
- Establishing, changing or reviewing a base design or its defaults.
- Building or reviewing any screen, page or component where the rule matters.
- Settling a disagreement between visual direction, density, hierarchy or motion.
- For a dashboard, admin console, mobile app, product style choice or product surface, load `product-ui-design`.
- Not for: one component's structure (`sidebar-design`, `shadcn`), tokens
  (`tailwind-design-system`), motion-only review (`animate`), an accessibility
  audit (`wcag-accessibility`) or copy. Use the operational skill after this one.

## The canon references
Read the one that owns the question; each cites its sources and separates the
source rule from the screen adaptation. The named companion skill owns its
tokens and rules and wins on conflict; the numbers here are starting points.

| Reference | Sources | Use for |
|---|---|---|
| `references/grid-and-layout.md` | Müller-Brockmann, Vignelli, SBB, Rand | grid, columns, rhythm, margins, wayfinding |
| `references/typography-and-literacy.md` | Bringhurst, Dondis, Hara, IBM | type, scale, measure, hierarchy, whitespace, tokens |
| `references/color-interaction.md` | Albers, Wada | colour relativity, combinations, ramps, contrast |
| `references/information-design.md` | Tufte, Bloomberg, Linear, Stripe | data, density, navigation, forms, errors |
| `references/interaction-and-usability.md` | Norman, Krug, Apple HIG, Victor, WWDC 2018 | signifiers, feedback, conventions, direct manipulation, springs |
| `references/craft-and-material.md` | Rams, Kare, Teenage Engineering, Refactoring UI, Kowalski | reduction, icons, controls, hierarchy, motion |

## Base design pass
Run in order when establishing or auditing a base design. The detail lives in
the reference and the named companion skill.

1. **Grid and rhythm.** Pick one job-specific grid and a 4px or 8px base unit;
   use a 12-column grid, or 4, 8, 12 or 16 columns at the breakpoints the layout
   needs, with spacing in 4/8px steps. Vertical rhythm is a multiple of one line;
   margins are deliberate and asymmetric. (`better-layout`)
2. **Type.** One family or a restrained pair; a 5 to 7 step token scale; as many
   sizes on a view as the hierarchy needs (heading levels descend; labels and
   captions may add a size); body line-height 1.5 to 1.6, headings near 1.1;
   measure 60 to 75 characters for prose, 40 to 50 for columns; sentence case,
   flush left; weight, colour and space carry the rest. (`better-typography`)
3. **Colour.** Name roles (surface, text, border, accent, status) as 2 to 4
   colour recipes. Build ramps in a perceptual space (OKLCH), not equal
   arithmetic steps. Test every pair on its real surface: 4.5:1 for body text,
   3:1 for large text, controls, focus and graphics; never colour alone. Keep
   chrome neutral and spend saturation on semantic roles. (`better-colors`,
   `better-accessibility`)
4. **Information.** Show the data; remove non-data ink until further removal
   changes the reading; keep units, labels and provenance. Choose density by
   task (analysis dense, consumer sparse); use small multiples, sparklines and
   right-aligned tabular numerals where they help. (`dataviz`)
5. **Interaction.** Every control has a visible signifier; feedback starts
   within 0.1s; actions are reversible or undoable; errors are prevented or
   explained beside the cause. Track direct manipulation 1:1, respond on
   pointer-down, keep springs interruptible, never make hover or a gesture the
   only path; keyboard parity and discoverable shortcuts.
   (`better-accessibility`, `apple-design`, `animate`)
6. **Craft.** As little design as possible: functional colour, one consistent
   icon grid and stroke, tested at rendered size; warm, honest empty and error
   states; details verified at 1x. (`better-ui`, `impeccable`)
7. **Usability check.** Screens are self-explanatory, scannable and
   conventional unless clarity wins; run the trunk test and the stress cases
   (long text, large counts, zero items, errors, dark mode, RTL, zoom, reduced motion).

## Non-negotiables
- One primary action per view: solid and high contrast. Secondary is outline or
  lower contrast; destructive styling only when destruction is the primary act.
- Hierarchy comes from weight, colour and space before size; two font weights
  usually suffice (400 and 600/700).
- Fewer borders: separate with space, a surface change or a shadow; offset
  shadows vertically.
- Test icons unlabelled, one concept per icon, on a 16/24/32px grid.
- Hit areas: 24px minimum, 44px in touch contexts; visible focus; disabled
  state dimmed, not just lower contrast text.
- Motion is earned by frequency: follow `animate`'s frequency table (none for
  100+ times a day or keyboard actions; near-imperceptible only at tens a day),
  then its decision tables (press 100 to 160ms, tooltips 125 to 200ms,
  dropdowns 150 to 250ms, modals and drawers 200 to 500ms); exits about 20%
  faster (`references/craft-and-material.md`); transform and opacity only,
  reduced motion honoured.
- Every number has a unit, a source and a freshness signal; stale or empty
  data says so, not a plausible zero.

## Traps
- Tufte minimalism read as "delete labels, axes or units".
- Bloomberg density applied to a consumer screen.
- A print grid enforced on reflow, zoom and user font scaling.
- Golden ratio, 66-character measure or 1.20 leading treated as universal laws.
- Albers or Wada treated as an accessibility pass; CMYK-derived hex checked
  without contrast maths.
- "Don't make me think" read as removing all complexity.
- Confirm-everything instead of undo, or gestural/hover-only navigation.
- Teenage Engineering quirks or Refactoring UI's 2018 look copied as a style.
- Hara's emptiness used to excuse low contrast, missing labels or blank screens.

## Review output
When reviewing a base design or a UI change, report one table with Severity,
Location, Before, After, Source and Why, citing the rule and the reference that
owns it. HIGH breaks hierarchy, readability, accessibility or a primary path;
MEDIUM harms density, states, consistency or performance; LOW is polish. State
which references you checked and give Block / Needs changes / Approve.

## Checklist
- [ ] Grid, spacing unit, breakpoints and margins chosen and documented
- [ ] Type scale, body size, line-height and measure set; hierarchy carried by weight, colour and space without gratuitous sizes
- [ ] Colour roles and recipes defined; contrast and non-colour signals verified
- [ ] Data, density, units and empty/stale states handled
- [ ] Signifiers, immediate feedback, undo, error handling and keyboard parity present
- [ ] Icons, states, empty states and detail verified at rendered size
- [ ] Usability pass: self-explanatory, scannable, trunk test, stress cases
- [ ] Traps checked; review output cites the sources and reference files
