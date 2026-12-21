---
name: sidebar-design
description: Design or review an app sidebar, navigation rail or dashboard command panel: anatomy, density, row states, live widgets, collapse and responsive behavior. Use when building or critiquing a sidebar; not for general page layout (`better-layout`) or visual polish (`better-ui`).
metadata:
  audience: builder, reviewer
---
# Sidebar Design

## When to use
- Building or redesigning an app sidebar, icon rail, contextual workspace
  panel, dashboard command sidebar or mobile navigation sheet.
- Reviewing hierarchy, density, selected states, embedded widgets or collapse
  behaviour.
- Not for: page layout, grouping or breakpoints (`better-layout`), component
  polish and motion (`better-ui`), typography (`better-typography`), hit-area
  and keyboard minimums (`better-accessibility`), a full accessibility audit
  (`wcag-accessibility`) or shadcn composition (`shadcn`). This skill owns
  sidebar structure, content and states. For the foundational canon, load
  `design-canon`. For the whole product surface around it, use `product-ui-design`.

## Pick the role first
- **Navigation**: destinations plus account. Quiet, shallow, always visible.
- **Workspace/context**: navigation plus the current workspace, pinned objects
  or recent history.
- **Command center**: navigation plus live status, one compact widget and quick
  actions. Only for daily-driver tools with real live data and honest states.

Do not make every sidebar a command center, and do not copy every section from
a showcase mockup. If a block does not help someone choose or move, cut it.
`references/patterns.md` distils the source examples.

## Anatomy, top to bottom
1. **Brand row**: logo or workspace name, workspace switcher and a collapse
   control. At most one search or utility icon.
2. **Primary action** (optional): one high-contrast button with a label and an
   optional shortcut. Never two competing CTAs.
3. **Mode tabs** (optional): 2 to 4 segmented modes when the product has
   genuinely distinct surfaces. Otherwise skip.
4. **Primary navigation**: 3 to 6 rows with icon, label and optional count. The
   active row has a filled surface, not just coloured text.
5. **Context section**: pinned items, active nested tree, recent runs or saved
   reports. Cap visible items and offer one expand or more control.
6. **Live slot** (command center only): one compact KPI, sparkline, heatmap or
   usage card. Show state, last refreshed and failure honestly.
7. **Footer**: person or workspace identity and settings. If credits or usage
   appear, pair the value with its limit and state.

Keep the header and footer fixed and scroll the middle. An icon rail keeps the
active indicator and an accessible name for every icon.

## Rules
- At most one primary action and one live widget, only when the role earns them;
  exactly one active navigation row when a destination is active. Every extra
  block must earn its scan cost.
- Row hit areas follow `better-accessibility`: 24 x 24px minimum, around 40px
  on desktop when density permits and 44 x 44px in touch contexts, with the
  clickable surface filling the row. Icons about 16 to 20px; labels truncate
  instead of wrapping; counts align to the trailing edge.
- Selected state is a clear fill with label and icon contrast in both themes.
  Hover is distinct, disabled and paused are states, not decoration. Do not use
  a pill around every row.
- Group with space; use a separator only between major sections. Uppercase or
  monospaced micro labels are optional section markers, not every-row styling.
- Start from project tokens. In an unopinionated project, pick a warm off-white
  or deep charcoal surface, one accent for primary/active, monochrome icons and
  brand marks only in context rows. Dark mode is a designed palette, not an
  inverted light mode.
- Live widgets show freshness and errors, not stale numbers presented as
  current. No fake live dots; keep the status signal sparse and semantic.
- Add row actions only where the row's job implies one (play, toggle, plus,
  ellipsis). Keep the row's navigation target separate from its action target.
- Use semantic HTML: `<aside>` or `<nav aria-label>`, links for destinations,
  buttons for actions, `aria-current="page"` on the active item, visible focus
  and accessible names on icon-only controls. Shortcut hints shown in labels
  must work.
- Responsive: wide is the full sidebar; medium may use an icon rail or narrower
  sidebar; narrow uses a drawer or sheet that restores the active item and
  scroll position. Never squeeze a command center into an icon rail.

## States and stress
- Cover default, hover, focus, selected, disabled, loading skeleton, empty
  context, error and stale live data.
- Test long translated labels, long workspace names, large counts, reduced
  motion, zoom and RTL. Mirror logical padding; keep action buttons trailing
  unless the platform convention says otherwise.
- A sidebar that needs every widget daily may need a different information
  architecture: promote the most-used context to the main view and keep the
  sidebar to navigation plus one status block.

## Review output
For a standalone review, return one table with Severity, Location, Before,
After and Why. HIGH breaks navigation or hides the primary action; MEDIUM harm
hierarchy, density, states or collapse; LOW is polish. Cite `path:line` or the
exact screen and component. List the states checked and give Block / Needs
changes / Approve.

## Checklist
- [ ] Role chosen (navigation, workspace or command center); every section justifies itself
- [ ] Brand, optional CTA, navigation, context, live slot and footer follow the anatomy order
- [ ] At most one primary action and one live widget, only when the role earns them; one selected row when active
- [ ] Selected, hover, focus, disabled, loading, empty, error and stale states covered
- [ ] Hit areas follow `better-accessibility` (24px minimum, around 40px desktop, 44px touch); labels truncate; counts align; action and navigation targets separate
- [ ] Fixed header/footer, scrollable middle; wide, rail and drawer behavior tested
- [ ] Live data shows freshness and errors; no fake status; separators and pills restrained
- [ ] Semantic nav/aside, aria-current, visible focus, working shortcut hints
- [ ] Long labels, large counts, zoom, reduced motion, dark mode and RTL checked
