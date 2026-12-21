# Dashboards and admin consoles

Use with `product-ui-design`, `design-canon`, `dataviz`, `sidebar-design` and
`better-layout`. Source facts from primary design-system docs are cited at the
end; the rest is the production adaptation.

## Pick the archetype first
One screen has one primary job. Choose the archetype before composing panels.

| Archetype | Job | Core layout | Density | Avoid |
|---|---|---|---|---|
| Operational monitor | Watch a live system and catch exceptions | status strip, alerts, live tables and trends | compact | exploratory filters that hide incidents |
| Analytical explorer | Answer a question from data | filter bar, primary chart, breakdown table, detail panel | comfortable or switchable | decorative KPIs with no drill-down |
| Admin / CRUD | Find and change records safely | search, saved views, table, row/detail surface, actions | compact | charts that do not help the task |
| Reporting | Produce and share a period view | period selector, summary, charts, exportable table | comfortable | live data presented as a fixed report |
| Command center | Run one daily workflow | fixed navigation, primary canvas, one live widget | compact | cramming every widget into the sidebar |

A screen that tries to be a monitor, an explorer and a report at once fails all
three. Split them.

## Shell and hierarchy
- **Navigation:** sidebar or top nav holds destinations. Side navigation is
  typically 240 to 320px wide and collapses to an overlay or rail on narrow
  widths; the main content area keeps at least 320px for 400% zoom reflow.
  See `sidebar-design`.
- **Header:** one page header per page (not inside modals or drawers): page
  title, scope (workspace, environment, account), period, global filters, page
  actions. Keep page actions capped: about one primary and up to three secondary
  actions, never a primary action in both the header and the content. A page
  title names the measure, geography and period when the page is a report.
- **Summary strip:** a small set of figures that answer the screen's question
  (typically 3 to 6). Each has a label, value, unit, source or period, and a
  freshness signal. A KPI or summary sits before its chart. If a figure does not
  change a decision, remove it.
- **Primary canvas:** the main table, chart or workspace, sized by the job.
  Secondary panels support it; they never compete. Cap charts at about three per
  row; secondary panels are not a dumping ground.
- **Detail surface:** row or item detail opens in a drawer, side panel or
  dedicated route that keeps the parent context and supports back. A side-by-side
  drawer suits context views; a blocking overlay suits a focused task with a
  primary/secondary footer and an unsaved-close confirmation. Deep-link where
  users share links.
- **Footer/status:** last updated, data window, environment and pagination or
  load-more controls. One banner at a time; actionable warnings persist rather
  than auto-dismiss.

Use a 4px or 8px spacing base and a 12-column grid (16 columns only for a
16-column system such as Carbon). Layout widths from shipped systems cluster
around: narrow long-form 864px, dashboard 1296px, with wide breakpoints at
1440px, 1768px and beyond. Let tables and canvases go full-bleed on wide
screens; reading text stays 60 to 75 characters and GOV.UK-style forms cap
around two-thirds width. Match the project's breakpoints; test at 375, 768,
1024 and 1440.

## Density and sizing
- Provide **one default density** chosen for the session length and expose a
  switch only when the product serves both groups; persist the choice. Do not
  apply compact density on touch devices or phones.
- Documented table row sizes span 24, 32, 40 (default), 48 and 64px (Carbon;
  64px is xl for two-line rows, and pagination does not match xl row height),
  with header, toolbar and pagination matching the row height and about 16px
  cell padding. Start compact around 32 to 40px and comfortable around 44 to
  64px; the default row is around 40px. Keep touch targets at 44px or more.
- Controls, labels and spacing scale with the density mode; do not squeeze
  individual controls. Use tabular numerals for changing values; right-align
  numbers, left-align text.
- Tap areas stay accessible even when a table row is compact; on touch the row
  overflow action remains visible.

## Tables and lists
- **Structure:** use a real table for tabular data, never for page layout. Give
  it a caption that reads like a heading and `scope` on header cells; right-align
  numeric columns; keep at least three columns when a table is the right form.
- **Column priority:** show the columns needed for the scan, put the rest in
  column controls or the detail surface. A table with 15 columns at rest is a
  data dump.
- **Controls:** sortable headers with a visible sort indicator; filter bar or
  column filter; pagination (page size shown) or virtualised infinite scroll with
  a clear end. Pagination controls show a bounded set of pages (for example up
  to 7 pages on small screens, up to 14 on larger screens) with ellipses. Never
  silently truncate results.
- **Toolbar and selection:** keep toolbar actions bounded (around five) and move
  the rest to overflow. Row selection starts with no rows selected; when rows
  are selected, show a batch bar naming the count and actions. Following Carbon,
  the batch bar replaces row actions while the toolbar and filters remain;
  following Polaris index tables, the selection bar replaces the filter row.
  Pick one pattern for the product and keep it consistent.
- **Rows and actions:** row click or peek opens detail; row actions (edit,
  delete, open) are separate from the navigation target. Destructive actions
  are undoable or confirmed; a bulk destructive action names the count, confirms
  scope and keeps selection for retry if it fails.
- **State:** keep sort, filter, selection, page and scroll when moving to detail
  and back. Reset page and selection when the query or filters change. Deep-link
  view state where shareable.
- **Responsive:** do not shrink a dense table into unreadable text. Below the
  small breakpoint, index tables adapt to lists or priority-column rows, with the
  same actions. If a matrix must scroll, pin the first column and the header and
  signal the overflow; reflow everything else at 320px.

## Filters, time and views
- Filters show as chips or a compact bar; each chip is removable, and clear-all
  appears when any filter is active. Keep the count of matches, including zero.
  Put hidden filters behind an indicator with a count and clear control; never
  bury multiple filter categories in an overflow menu.
- Debounce filter input around 300ms with an abort or request-ID guard against
  out-of-order results. On failure keep the controls and offer retry rather than
  clearing the query.
- Date and period presets name their range explicitly; show resolved dates,
  timezone and comparison period. Store timestamps in UTC and display local,
  with a stated convention where the data is interpreted (see `testing` for
  timezone and day-boundary tests).
- Put filter, sort and view state in the URL for shareable views. Saved views
  store stable backend values, never visible labels, row indices or cursors, and
  are shareable or private per user. Custom views open without a row selected.
- Default to a sensible first view over an empty state. Filtering resets to the
  first page. Offer reset to default.

## Data truth and states
Cover every one of these explicitly on each data surface:
- **Order:** resolve loading, error, empty and content states in a clear order so
  a failed fetch never shows "no data". Skeleton for initial content; delay a
  spinner about 200 to 300ms so fast responses do not flash, but show it
  immediately for known-slow loads. Keep tabs and headers visible while a panel
  loads.
- **Empty:** first-run empty with the action that creates the first record;
  filtered empty says which filter caused it and offers Clear filters, not
  Create. One primary and at most one secondary action. Keep description copy
  short: Stripe's guidance is under 14 words per sentence; aim for one or two
  sentences.
- **Partial:** some panels loaded, some failed; each panel carries its own error
  and retry.
- **Stale:** show "last updated" and a refresh control; do not present cached
  numbers as current. Live indicators are honest and rare.
- **Offline:** keep the last loaded data visible with a clear offline indicator,
  retry when the connection returns, and never replace loaded data with a false
  empty or error page.
- **Error:** say what failed, what to do, keep filters and input, offer retry.
  Permission-denied explains the role or scope needed. For forms, show a focused
  error summary at the top of the main content and inline field messages with
  the same wording; validate on submit and re-validate on submit after an error,
  preserve input and focus the first error. If adopting after-field validation
  from Polaris, Apple HIG or Stripe (see `design-canon` for the Stripe
  guidance), name that source, since GOV.UK validates on submit.
- **Notifications:** inline messages for local feedback; one banner at a time;
  record whether a toast auto-dismisses (only informational or success messages,
  never critical or actionable ones without a persistent path). Keep one
  actionable action per message.
- **Aggregates and counts:** show the denominator, period and definition behind
  a total; a count counts every row matching the visible filter. Cite the source
  of each metric, title charts with measure, geography and period, annotate with
  short notes (about 50 characters), use a zero baseline where appropriate and
  never encode meaning by colour alone.
- **Format:** units, currency, compact notation and precision are consistent and
  accessible (full value in detail or tooltip).

## Charts
Charts are part of the answer; KPI before chart. Pick the form from the question
(`dataviz`): line for change over time, sorted bar for category comparison,
stat tile for a single current number with comparison, table when a table
answers it better. Use fixed chart heights across states and about three per row
(Stripe's 180px and 320px chart heights are a useful starting point); avoid
panels narrower than about 200px. Remove chartjunk, label units and axes, keep
series colours in a fixed order: up to about 6 categorical colours per `dataviz`,
grouping the tail into Other (Atlassian documents 8 ordered chart colour tokens
used in order), and make the chart and its table reachable from each other.

## Actions, permissions and audit
- Primary action names the object ("Create invoice"), not "Submit". Secondary
  actions are outline or quiet; destructive styling only when destruction is the
  action. Page actions: about one primary and up to three secondary.
- Show what the current role can do: hide what is irrelevant, disable with a
  reason what is blocked, explain permission gaps rather than failing silently.
- Long-running actions show progress, block double submission with a pending
  state, survive navigation or say what happened, and offer undo where the data
  permits. Warn on unsaved changes before closing a focused task. Record who
  changed what when the domain needs an audit trail.
- Keep keyboard and command paths discoverable (command palette, visible
  shortcut hints, search); experts gain speed, others keep the buttons.

## Mobile adaptation
Do not squeeze the desktop table into a phone. Keep the summary strip as a
vertical summary, lead with exceptions or primary records, and open detail as a
full screen or sheet. Index tables become lists; preserve the active filter as
a visible summary and keep the main content at a 320px reflow floor. Touch
targets and bottom actions follow `references/mobile.md`.

## Checklist
- [ ] One archetype and one primary job per screen
- [ ] Header, summary, primary canvas, secondary panels and detail surface fixed
- [ ] Density chosen for session length; default row around 40px; tabular numerals
- [ ] Table columns prioritised; sort/filter/selection/bulk bar/pagination/end state covered
- [ ] Filters visible, removable, debounced and URL-persisted; saved views use stable values
- [ ] Loading, error, empty, filtered-empty, partial, stale, offline and permission states in order
- [ ] Error summary and inline errors match; input preserved; pending actions block double submit
- [ ] Aggregates show source, denominator, period and definition; charts capped and labelled
- [ ] Narrow-screen adaptation keeps actions and records usable
- [ ] Keyboard path, focus order, permissions and destructive safeguards verified

## Sources (accessed 2026-12-21)
- IBM Carbon: https://carbondesignsystem.com/building-blocks/core/components/data-table/usage/ ; https://carbondesignsystem.com/building-blocks/core/components/data-table/style/ ; https://carbondesignsystem.com/building-blocks/foundations/2x-grid/overview/ ; https://carbondesignsystem.com/building-blocks/foundations/spacing/overview/ ; https://carbondesignsystem.com/patterns/empty-states/ ; https://carbondesignsystem.com/patterns/notifications/ ; https://carbondesignsystem.com/patterns/loading/ ; https://carbondesignsystem.com/patterns/search/ ; https://carbondesignsystem.com/patterns/filtering/ ; https://carbondesignsystem.com/components/button/usage/
- Shopify Polaris: https://shopify.dev/docs/api/polaris/using-polaris-web-components ; https://shopify.dev/docs/api/app-home/latest/patterns/templates/homepage ; https://shopify.dev/docs/api/app-home/latest/patterns/compositions/metrics-card ; https://shopify.dev/docs/api/app-home/latest/patterns/compositions/index-table ; https://shopify.dev/docs/api/app-home/latest/web-components/layout-and-structure/page ; https://shopify.dev/docs/api/app-home/latest/web-components/feedback-and-status-indicators/empty-state ; https://shopify.dev/docs/apps/build/app-home/migrate-from-polaris-react/index-filters
- Atlassian: https://atlassian.design/foundations/spacing ; https://atlassian.design/foundations/grid ; https://atlassian.design/components/navigation-system/layout/usage ; https://atlassian.design/components/page-header/usage ; https://atlassian.design/components/dynamic-table/usage ; https://atlassian.design/components/pagination/usage ; https://atlassian.design/components/empty-state/usage ; https://atlassian.design/components/flag/usage ; https://atlassian.design/components/banner/usage ; https://atlassian.design/components/inline-message/usage ; https://atlassian.design/foundations/color/data-visualization-color
- GOV.UK: https://design-system.service.gov.uk/styles/layout/ ; https://design-system.service.gov.uk/components/table/ ; https://design-system.service.gov.uk/components/error-summary/ ; https://design-system.service.gov.uk/components/error-message/ ; https://design-system.service.gov.uk/components/pagination/ ; https://design-system.service.gov.uk/patterns/validation/ ; https://design-system.service.gov.uk/patterns/question-pages/ ; https://www.gov.uk/guidance/content-design/writing-for-gov-uk ; https://brand.design-system.service.gov.uk/data/charts-guide/
- Linear: https://linear.app/docs/display-options ; https://linear.app/docs/filters ; https://linear.app/docs/custom-views ; https://linear.app/docs/select-issues ; https://linear.app/docs/search ; https://linear.app/changelog/2024-03-20-new-linear-ui ; https://linear.app/blog/how-we-redesigned-the-linear-ui
- Stripe: https://docs.stripe.com/stripe-apps/style ; https://docs.stripe.com/stripe-apps/components/datatable ; https://docs.stripe.com/stripe-apps/components/focusview ; https://docs.stripe.com/stripe-apps/patterns/loading ; https://docs.stripe.com/stripe-apps/patterns/empty-state ; https://docs.stripe.com/stripe-apps/patterns/chart-layout ; https://docs.stripe.com/stripe-apps/patterns/filter-controls
- Bloomberg (library guides; official stories returned 403): https://library-guides.imperial.ac.uk/bloomberg/getting-started ; https://guides.library.stanford.edu/bloomberg_terminal/tips_tricks ; https://guides.library.upenn.edu/bloomberg/keyboard
