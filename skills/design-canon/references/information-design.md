# Information design canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `dataviz`, `better-ui` and `design-canon`.

## Edward Tufte - information design (VDQI 1983/2001; Envisioning Information 1990; Beautiful Evidence 2006)

- **Idea.** "Above all else show the data." Information design is about density with clarity:
  data-ink ratio, small multiples, layering and separation, and detecting graphical deception
  (design variation vs data variation).
- **Source rules.** Sparklines are "small, intense, word-sized graphics with typographic
  resolution", with a data-ink ratio of 1.0, no frames, ticks or non-data furniture, quantified by
  nearby numbers. The shrink principle: shrinking an ECG to 75 percent of its original size leaves
  56 percent of the area and stays readable. Chartjunk pages: VDQI 106 to 121; Envisioning
  Information 52 to 65; Beautiful Evidence 158 to 159 and 170 to 179. The data-ink formula (data-ink
  divided by total ink), the five directives and "1 + 1 = 3" are well-attested secondary summaries,
  not on Tufte's fetched pages.
- **Screen.** Remove chart borders, heavy gridlines, shadows and redundant legends until further
  removal changes the reading. Put sparklines beside table figures; use small-multiple tiles for
  repeated comparisons; keep units and labels. Ink reduction is not information reduction.
- **Misuse.** Removing labels, axes or units; applying sparse Tufte charts to interaction states,
  navigation or commerce trust cues.
- **Not for screens.** Print page-layout specifics and historical chart criticism.

## Bloomberg Terminal - information density

- **Idea.** A professional terminal optimizes for expert speed and density: color-coded keys,
  command mnemonics and multiple panes.
- **Documented rules.** Keyboard colours encode function: yellow for the 11 market sectors, green
  for actions (GO, MENU, HELP), red for cancel/log off, black for tickers and codes. Grammar:
  `TICKER <MARKET> FUNCTION CODE <GO>`, for example `AAPL <EQUITY> <GO>`; short function codes such
  as DES, TOP, HELP, CHEAT, ALRT, ECST, W, BPS, LAST, GRAB. Up to 4 panels at login, switched with
  the PANEL key; the active panel has a blue cursor; typical station has two monitors. Command line
  autocomplete and hierarchical menus. Bloomberg ships color-vision-deficiency palettes (`PDFU
  COLORS <GO>`). (Fixed-width grid dimensions, row heights and font sizes are not documented in the
  fetched primary sources.)
- **Screen.** Persistent command bar plus short aliases; colour roles for status, not decoration;
  cap desktop workspaces around 4 panes with one clearly active; right-aligned tabular numerals in
  fixed columns; autocomplete over memorization. Always keep a discovery path.
- **Misuse.** Bloomberg density on consumer UI; codes with no discovery path; color-only meaning;
  multi-monitor assumptions on web and mobile.
- **Not for screens.** Terminal keys, ticker conventions, hardware and always-on news streams.

## Linear - keyboard-first UI

- **Idea.** Speed is a feature; a keyboard-first product removes navigation friction for experts and
  stays out of the way.
- **Documented rules.** Cmd/Ctrl K opens the command menu; `/` searches issues, projects, docs and
  IDs like LIN-123; `?` opens the searchable shortcut list. `G` then `I` or `M` navigates; `O` then `I`
  searches issues; `C` creates an issue; Option C uses a template; `J`/`K` move; `X` selects; Cmd A
  selects all; Space peeks. Display: Shift V, Cmd B list/board, Cmd F search the view. Search caps
  at 500 results with scopes `i p u t l f d`. The 2024 redesign added a mode that disables pointer
  input to practise shortcuts; the team used LCH instead of HSL and cut theme variables from 98 to 3
  (base, accent, contrast). Right-click menus reveal shortcuts.
- **Screen.** One command palette plus `/`; discoverable single-key actions for frequent operations;
  show the shortcut in menus; `?` cheat sheet; keyboard and mouse parity; keep a performance budget.
- **Misuse.** Single-letter shortcuts on infrequent or consumer actions; shortcuts with no hints;
  keyboard-only exclusion; copying tool chrome into marketing pages.
- **Not for screens.** Issue-tracker workflows, team models, Electron detail.

## Stripe - docs and checkout

- **Idea.** Documentation behaves like an application: live examples, copyable code, precise errors.
  Checkout removes ambiguity with a clear summary, autofill and errors next to their cause.
- **Documented rules.** Docs: the reader's test key is injected into code samples, with checklists,
  collapsible sections and conditional content; API reference is resource-first (Charges: endpoints
  and events) with seven client libraries. Error model: api_error, card_error, idempotency_error and
  invalid_request_error; `message` is user-facing, `param` tells you where to show the message,
  `doc_url` links to docs. Checkout: order summary with subtotals, tax, shipping, trials and
  discounts; 100+ payment methods; 15 branding settings on full page, 70 embedded, full CSS in
  Elements; sessions expire after 24 hours by default. Payment Element validates and localizes errors for 17
  listed decline codes; Address Element autocomplete supports 236 regional formats and 27 countries;
  preview widths 750px desktop and 320px mobile; inputs at least 16px on mobile. The 2021 study of
  the top 200 North American ecommerce sites found 96 percent had five or more basic checkout
  errors, 51 percent lacked address autocomplete, 36 percent did not group card digits in fours and
  56 percent took over three minutes. Address autocomplete added about 0.8 percent conversion;
  specific decline messages lifted retry up to 3.5 percent. 2025 guidance: validate on field
  completion, not mid-keystroke; MM/YY auto slash; AmEx 4-6-5 grouping; Luhn check; errors next to
  or below the field; decline above submit with field feedback; autofocus the first error; preserve
  input; disable Pay with a spinner or "Processing...".
- **Screen.** Single-column checkout; visible labels; browser or provider autofill; proactive field
  errors plus a summary; preserve input and focus the first error; plain decline messages with a
  next step; live examples and copyable code in docs.
- **Misuse.** Two-column docs for a small docs set; live keys without authoring validation; error
  detail that helps card testers; density or upsells that surprise the total.
- **Not for screens.** Monetary rates, card-network rules and PCI legal detail.

## Contradictions worth keeping

- Tufte's minimal ink clashes with Bloomberg's dense panes. Resolve by task: analysis consoles may
  be dense; consumer checkout stays sparse.
- Stripe's deliberate trust cues and summaries are not chartjunk; they reduce uncertainty about
  money.
- Linear keeps dense navigation because its users live in it; a consumer app should not copy that
  chrome.

## Sources (accessed 2026-12-20)

- Tufte: https://www.edwardtufte.com/book/the-visual-display-of-quantitative-information/ ;
  https://www.edwardtufte.com/book/envisioning-information/ ;
  https://www.edwardtufte.com/notebook/sparklines-history-by-tufte-1324-to-now/ ;
  https://www.edwardtufte.com/notebook/chartjunk/
- Bloomberg: https://professional.bloomberg.com/support/documentation ;
  https://guides.library.cornell.edu/bloomberg_intro/keyboard ;
  https://guides.lib.byu.edu/bloomberg/KeyFunctions
- Linear: https://linear.app/enablement/guides/navigating-linear ; https://linear.app/docs/search ;
  https://linear.app/changelog/2024-04-03-swimlanes ; https://linear.app/blog/invisible-details ;
  https://linear.app/now/how-we-redesigned-the-linear-ui
- Stripe: https://docs.stripe.com/api/errors ; https://docs.stripe.com/payments/checkout ;
  https://stripe.com/guides/north-american-checkouts-in-2021 ;
  https://stripe.com/resources/more/mobile-checkout-best-practices-for-ecommerce-businesses
