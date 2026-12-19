# Sidebar pattern notebook

Source: Dobroslav Radosavljevic, "Sidebar design", X, 18 Dec 2026,
https://x.com/dobroslav_dev/status/2133953775572595088. Ten sidebar mockups
published alongside Gelatin UI (https://gelatinui.com).

Treat this as a pattern study, not a specification. The images are tall
showcase posters; production sidebars are usually 240 to 320px wide and show
one role, not every widget. Do not add Gelatin UI or any component library as a
dependency for these patterns; use project components or the `shadcn` skill.

## What repeats across all ten

- A single floating sheet with a top identity row, primary action or search,
  navigation rows with counts, a contextual middle and an identity footer.
- Icon plus label rows; selected row filled with a neutral tone; counts aligned
  to the right; a single accent for status or brand context.
- One or two high-value context blocks instead of raw lists: nested active
  tree, pinned workflow cards, recent runs, low-stock rows, mini calendar or
  deal deadlines.
- Compact live signals: environment selector, small KPI card, sparkline, bar
  chart, progress bar, connection dots, or now-playing card.
- Rounded outer container, generous inner padding, rounded row and card radii
  that stay concentric, and restrained separators only between major sections.
- Footer with person avatar, role and sometimes team avatars, settings or
  workspace switcher. The account anchor is always at the bottom.
- The surrounding grid/dot texture is presentation framing; do not ship it as
  product UI.

## The ten examples

The Role column uses the three roles from the skill. Several mockups mix in
command-style widgets; pick one role for a production build and keep only the
blocks that role earns.

| Example | Role | Sections worth borrowing | Do not copy blindly |
|---|---|---|---|
| Quire, research (light) | Workspace/context | Brand + New research CTA; library/notebooks/web monitor counts; open notebook tree with nested items and counts; research history with relative times; model selector and sources footer | Nested tree plus history plus model card all at once; keep the nested tree and one footer control |
| Voxwell, audio (dark) | Command center | Create audio CTA; feature rows with a Beta badge; voice library rows with avatar and play action; engine status dots; now-playing waveform card; credits meter | Now-playing and credits only fit a daily audio tool; do not add them to generic nav |
| Splice, workflows (light) | Command center | Team badge; search field; pinned workflow cards with icon chain, toggle and run count; last-24-hours bar chart | Pinned cards plus chart plus nav is dense; pick pinned items or chart |
| Roster, hiring (light) | Workspace/context | Segmented Hiring/People/Reports modes; Inbox count badge; role pipeline with stacked status bar; today's interviews with avatars and times; scorecards due | Three lower widgets; a pipeline bar plus today list is enough |
| Pulse, analytics (dark) | Command center | Environment selector (WEB); live visitors heatmap card with time axis; saved reports with sparkline and percentage; data source connectivity list | Fake live heatmap without metrics; real data and a refreshed timestamp required |
| Criterion, evals (dark rail + light panel) | Command center | Icon rail with active icon plus settings/avatar; main panel header, search, nav counts; model pool switches with brand marks; recent runs with progress rings and states; monthly spend progress; Compare models CTA | Two-column chrome and four lower blocks; use rail plus panel only when the app needs persistent destinations |
| Accord, sales (light) | Workspace/context | Mode tabs; target progress with large value and on-track dot; closing-this-week rows with logo, amount and day; connected apps with sync status | Money and deal lists are domain-specific; borrow progress plus deadline list, not the data model |
| Parcel, inventory (dark header + light body) | Workspace/context | Warehouse selector; order/tracking search; sales-channel rows with brand marks; low-stock rows with thumbnail and "2 left" warning; pickup card with progress | Two-tone header is strong but do not tilt a whole app into split surfaces; keep warning color for real urgency |
| Atrium, architecture (light) | Workspace/context | Project hero photo and code; team avatars; Drawings selected with nested A1/A2/A3 tree; linked files with versions; drawing preview card with review status and comment count | Large hero photo costs vertical space; use a small project header when the sidebar is narrow |
| Tempo, calendar (light) | Workspace/context | Mini month grid with event dots and selected day; today controls; schedule rows with time bars and attendees; local-time switch; time-zone footer chips | Full calendar in a sidebar only works for scheduling tools; keep the month grid to six rows and one day list |

## Translating a mockup into product UI

1. Pick the sidebar role before borrowing blocks.
2. Keep at most one primary action, one context list and one live widget.
3. Replace showcase data with real, fresh data; show empty, loading, error and
   stale states instead of inventing activity.
4. Use the product's tokens and components. The warm off-white, charcoal and
   muted green in the examples are a starting palette, not a mandate.
5. Keep keyboard facts true: shortcut hints shown in the UI must work.
6. On narrow screens, move to a drawer or sheet; do not hide primary actions
   inside a hover-only menu or an unlabelled icon rail.
7. Review for access with `better-accessibility`: hit areas at least 24px and
   44px in touch contexts (around 40px on desktop when density permits), visible
   focus, `aria-current`, logical reading order, and contrast in both themes.
