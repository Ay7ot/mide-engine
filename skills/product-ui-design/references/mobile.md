# Mobile product UI

Use with `product-ui-design`, `design-canon`, `apple-design` for gesture and
spring mechanics, `better-accessibility` and `animate`. Source facts are cited
at the end; "Screen" guidance is the production adaptation.

## Pick the platform before the look
- **Native iOS:** follow Apple HIG for navigation, sheets, controls, type and
  safe areas. Brand expression lives in type, colour, illustration and motion,
  not in inventing new navigation.
- **Native Android:** follow Material 3 for tonal colour, navigation, touch
  feedback and adaptive layouts; respect system back and predictive back.
- **Cross-platform / PWA:** keep platform expectations where they differ
  (navigation, back behavior, share, permissions, safe areas) and do not flatten
  both into an averaged hybrid. Share product tokens, not chrome.
- Confirm the platform and minimum OS in the brief. If unknown, design the shared
  content model first and keep platform shells thin.

## Navigation and flow
- **Top level:** iOS tab bars switch top-level sections; use the number needed
  and avoid overflow, because overflow becomes a More tab (for customizable
  iPad tab bars, aim for five or fewer default sections). Material bottom
  navigation bars hold 3 to 5 equal destinations in compact windows. More
  primary destinations move to a drawer or rail, not a sixth tab.
- **Hierarchy:** a stack per tab; push for deeper content, keep tab state and
  scroll position when returning. Do not reset the stack on tab switch. Android
  back is chronological and exits at the start destination; deep links build a
  synthetic back stack.
- **Modal vs push:** use a modal or sheet for a self-contained task or
  interruption (compose, pick, confirm), and a push for navigating deeper into
  content. A modal never contains another modal.
- **Sheets:** one sheet at a time, no stacking. Apple sheets put Cancel leading
  and Done trailing, never Cancel, Done and Back together; system detents are
  medium (about half) and large (fully expanded). Android uses bottom sheets
  with drag handles and half/full states. Include a grabber, support swipe to
  dismiss only when nothing unsaved is lost, and use full-screen presentation
  for complex or prolonged flows.
- **Back and deep links:** system back matches the stack; deep links restore the
  destination and parent context; cold-start deep links show a sensible parent.
- **Search:** a visible entry point, clear scope, suggestions and a broad default
  scope; recent and suggested queries; empty search says what can be found.
  Filtering stays visible as chips.
- **Onboarding and auth:** keep the first screen useful before a sign-up wall
  when the product allows it; request permissions at the moment they are needed,
  never on first launch; offer a clear "not now". For sign-in, use the platform
  credential manager or biometric prompt with device-credential fallback.

## Touch and layout
- **Targets:** Apple HIG minimum 44x44pt for hit regions (iOS default control
  44x44pt, minimum 28x28pt); Material 3 minimum 48x48dp; WCAG 2.2 AA minimum
  24x24 CSS px with a spacing exception, 44x44 at AAA. Keep spacing so a finger
  cannot hit two targets at once.
- **Thumb reach:** primary actions at the bottom and within reach; destructive
  or rare actions away from the primary thumb path. Do not put a critical action
  only in a top corner on a tall phone.
- **Adaptive layout:** Apple size classes (compact/regular) follow available
  space, not device or orientation. Android width classes: compact <600dp,
  medium 600 to 839dp, expanded 840 to 1199dp, large 1200 to 1599dp, extra-large
  >=1600dp; height compact <480dp, medium 480 to 899dp, expanded >=900dp.
  Width matters most; height matters for landscape and foldables. A rail or
  split view may replace a bottom bar on expanded widths (rail for 3 to 7
  destinations).
- **Safe areas:** respect notches, rounded corners, the home indicator and
  Dynamic Island with `env(safe-area-inset-*)`; use fallbacks, `viewport-fit=cover`
  where needed, and padding on fixed bars and sheets.
- **Type:** iOS body defaults to 17pt and text can be enlarged to at least 200%
  (Dynamic Type, minimum 11pt); Material 3 bodyLarge is 16/24. Use a readable
  body size (at least 16px on mobile web; smaller input text risks Safari focus
  zoom on some iOS versions, so test it). Support Dynamic Type or system text
  scaling without clipping or overlap; test long translations and RTL.
- **Keyboard:** input focuses into view, the primary action stays reachable
  above the keyboard, and the keyboard never covers the error or the CTA. Use
  the right input type, `inputmode` and autocomplete tokens (WCAG 1.3.5).
- **Orientation and tablet:** portrait first; landscape does not hide controls;
  tablets may use a rail/detail split, not a stretched phone. Do not lock
  orientation unless the task is inherently directional.
- **Scroll:** normal page scroll, no scroll hijacking; reflow at 320 CSS px
  without 2D scrolling except data tables, maps, video and games. Pull-to-refresh
  only where the platform expects it; infinite scroll shows a loading row and an
  end state.

## Lists, cards and content
- Rows for scannable records, cards for visual or heterogeneous items. Never put
  a card inside a card. Each row has one primary target and separate row actions
  (swipe, long-press, overflow) with a discoverable alternative.
- Progressive disclosure: summary row, then detail; do not dump every field into
  the list. Fixed avatar/thumbnail sizes prevent layout shift.
- Empty states say what goes here and the action to start; loading uses
  skeletons matching the final layout; error and offline states keep available
  content and offer retry.
- Search and filter state survive back navigation and resume where the platform
  allows. Provide a non-gesture path for every action.

## Forms on mobile
- Single column, labels above fields (floating labels only if the label stays
  visible and accessible), helper text before the error, errors next to the
  field with an error summary for long forms. Explain errors in text, not colour
  alone.
- Use the right input type, input mode, autocomplete and date/time controls;
  validate on submit or after a field is completed on native platforms, and on
  submit for web/PWA per `better-accessibility`; never validate mid-keystroke;
  preserve input after failure. Prefer choices over typing; never prepopulate
  passwords. On native iOS, HIG recommends enabling Next/Continue only when
  required data is entered; explain what is missing. On web and PWA, keep submit
  enabled until the request starts, validate on submit, then disable with
  progress and restore focus to the first error.
- Primary action is full-width at the bottom with safe-area inset; secondary
  action is quiet. Disable with progress while an async action runs, or keep
  inline progress and a cancel path.
- Destructive actions require a clear label and confirmation or undo; confirm
  significant completions; warn before unexpected irreversible data loss. Do
  not rely on a hidden swipe.

## Feedback, offline and PWA
- Acknowledge taps on press and keep the response within one frame. For waits,
  show progress inside the action, and delay a blocking spinner about 200 to
  300ms so fast responses do not flash. Optimistic updates come with undo or
  reconciliation when the server rejects.
- Respect reduced motion, dark mode and large text. Test in weak network and
  airplane mode: cached content stays readable, mutations queue or explain what
  failed, and the app says when data is stale.
- **PWA:** publish a manifest (name or short_name, 192px and 512px icons,
  `start_url`, `display`), viewport meta with `width=device-width` and zoom not
  disabled, `display: standalone` for an installed app, safe-area insets and an
  offline app shell. Service worker install is not PWA install: provide an
  install control and never block the task with an install prompt. Cache static
  assets cache-first, responsive data stale-while-revalidate, fresh data
  network-first, never cache POST, remove old caches on activate, and fall back
  to network when the cache is evicted.
- **Push:** Lighthouse fails the audit when notification permission is requested
  on page load, and Chrome docs advise against it; Android 13+ requires the
  runtime notification permission and new installs start off. Explain a specific
  notification type and ask in context after value is seen. Notifications
  deep-link to the right screen and never contain sensitive data.

## Performance and quality floor
- Reserve space for images and async content; responsive images and modern
  formats; avoid heavy blur, shadows and long lists without virtualisation on
  low-end devices.
- Keep the main thread free during transitions; animate transform and opacity
  with `animate`'s tokens; respect `prefers-reduced-motion`.
- Every interactive control has an accessible name and role; focus order and
  keyboard path work on web/PWA; screen readers announce loading, errors and
  status messages.
- Contrast 4.5:1 for normal text and 3:1 for large text (18pt or 14pt bold) is
  the `design-canon` floor, not a style choice. Never colour alone.

## Checklist
- [ ] Platform and minimum OS chosen; HIG/Material expectations respected
- [ ] Navigation: top destinations within platform limits, per-tab stack, state restored, back works
- [ ] Modal vs push vs sheet chosen; one sheet at a time; detents, dismissal and unsaved input covered
- [ ] Touch targets 44pt iOS / 48dp Android (24px WCAG minimum) with spacing; primary action thumb-reachable
- [ ] Size or window classes, safe areas, keyboards, Dynamic Type, landscape and tablet checked
- [ ] Lists, search, filters, empty/loading/error/offline states covered; every action has a non-gesture path
- [ ] Forms use correct input types, autocomplete, post-field validation on native or submit validation for web/PWA, and error placement
- [ ] Push/permission timing, deep links and PWA install/update/offline verified
- [ ] Reduced motion, dark mode, contrast, screen reader and performance checked

## Sources (accessed 2026-12-21)
- Apple HIG: https://developer.apple.com/design/human-interface-guidelines/tab-bars ; https://developer.apple.com/design/human-interface-guidelines/layout ; https://developer.apple.com/design/human-interface-guidelines/buttons ; https://developer.apple.com/design/human-interface-guidelines/accessibility ; https://developer.apple.com/design/human-interface-guidelines/sheets ; https://developer.apple.com/design/human-interface-guidelines/typography ; https://developer.apple.com/design/human-interface-guidelines/entering-data ; https://developer.apple.com/design/human-interface-guidelines/searching ; https://developer.apple.com/design/human-interface-guidelines/feedback ; https://developer.apple.com/design/human-interface-guidelines/notifications
- Android: https://developer.android.com/guide/topics/ui/accessibility/apps ; https://developer.android.com/develop/ui/views/layout/use-window-size-classes ; https://developer.android.com/develop/ui/compose/components/navigation-bar ; https://developer.android.com/develop/ui/compose/components/navigation-rail ; https://developer.android.com/develop/ui/compose/components/drawer ; https://developer.android.com/guide/navigation/navigation-principles ; https://developer.android.com/guide/navigation/custom-back/predictive-back-gesture ; https://developer.android.com/develop/ui/compose/designsystems/material3 ; https://m3.material.io/components/bottom-sheets/overview ; https://developer.android.com/develop/ui/views/notifications/notification-permission ; https://developer.android.com/identity/sign-in/biometric-auth
- MDN: https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/viewport ; https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Values/env ; https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Making_PWAs_installable ; https://developer.mozilla.org/en-US/docs/Web/Progressive_web_apps/Guides/Caching ; https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Global_attributes/inputmode
- W3C WCAG 2.2: https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html ; https://www.w3.org/WAI/WCAG22/Understanding/target-size-enhanced.html ; https://www.w3.org/WAI/WCAG22/Understanding/reflow.html ; https://www.w3.org/WAI/WCAG22/Understanding/orientation.html ; https://www.w3.org/WAI/WCAG22/Understanding/identify-input-purpose.html ; https://www.w3.org/WAI/WCAG22/Understanding/error-identification.html ; https://www.w3.org/WAI/WCAG22/Understanding/status-messages.html ; https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html
- Chrome: https://developer.chrome.com/docs/lighthouse/best-practices/notification-on-start ; https://developer.chrome.com/blog/notification-prompts-android
- Loading delay: https://docs.stripe.com/stripe-apps/patterns/loading
