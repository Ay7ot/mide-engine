# Components: mercyasuquo.com design language

Build from `tokens.css`. Write content in your own words. Sizes are desktop
values; "mobile" means 640px and below unless stated. Every icon-only control
needs an accessible name, a 44px hit area and a visible `:focus-visible` ring.
The source ships alternative variants for several sections; pick one per
section and keep the choice consistent.

## Shell

### Fixed nav
- 104px tall, `position: fixed`, width `min(1072px, 100% - 48px)`, 3 columns
  `1fr auto 1fr`. Transparent until scrolled.
- Brand left: sf 20px 700, -0.8px tracking. Links centre: 16px Cabinet 500,
  -0.64px, colour `--ink-2` (source uses #80838b, which is 3.48:1). Gap 24px.
  The current link is ink; a 4px blue dot sits 6px below it and scales in.
- Right cluster: 32px circular theme toggle, primary "Let's talk" pill. Gap
  32px on desktop, 10px at the 900px collapse.
- Once stuck (`scrollY > 40`): inner height 72px and a backdrop
  `color-mix(in srgb, var(--bg) 70%, transparent)`, `backdrop-filter: blur(14px)
  saturate(1.2)`, 1px bottom hairline. Transition 0.5s standard ease.
- At 900px and below: hide links and the nav CTA, show a 44px round burger
  (two 1.5px lines; the lines rotate plus and minus 45deg into an X while the
  button itself rotates 90deg). The sheet drops below the nav: 22px links,
  14px 16px padding, 18px hover radius, 8px gap, staged fade-and-rise from 0.08s
  to 0.26s. `aria-expanded` on the burger.

### Theme toggle
- 32px circle, sun and moon icons crossfade with a 0.7s spring rotate and
  scale (sun out: rotate 120deg scale .2; moon in: rotate -120deg to 0).
- Hover halo: `color-mix(in srgb, var(--blue) 12%, transparent)` growing from
  scale .4 to 1. Hover sun rotates 45deg.
- Persist in `localStorage.theme` and set `data-theme="dark"` on `<html>`
  before first paint to avoid a flash. Label reflects the next action.

### Footer
- Two variants: a minimal bar (copyright left, links right, hairline top) or
  the signature footer: 110px top padding, a drawn signature animated by a pen,
  a line of copy, CTA pair, then the same 13.5px Helvetica bar.
- Bar: grid `1fr auto 1fr`, 20px top padding, 1px `--line`, meta 13.5px
  Helvetica, links 20px apart in `--ink-2` turning ink on hover.
- Signature moment: if you build one, provide a reduced-motion fallback that
  shows the finished signature immediately.

## Primitives

### Button
- Pill, min-height 44px, padding 12px 16px, gap 4px, Cabinet 500 16px/1.4,
  -0.64px tracking, white-space nowrap, `overflow: hidden; isolation: isolate`.
- Primary: fill `--blue-ink` (#0079b8, accessible), white text, glass inset
  (`inset 0 0 0 1px rgba(255,255,255,.25), inset 0 4px 4px rgba(255,255,255,.25)`),
  hover `--blue-ink-hover`. Add the source's cursor spotlight as a decorative
  radial `120px 60px` white 35% layer following `--mx`/`--my` at opacity 0 to 1.
- Ghost: `--ghost` fill, ink text; hover mixes 7% ink into the ghost colour.
- Arrow 14px: right by default; external rotated -45deg; "down" rotated 90deg.
  On hover the first arrow exits and a second enters with an 80ms delay. Active
  state scales the whole button to .96.
- Never put a second primary button in the same section head or hero.

### Eyebrow and section head
- Eyebrow: Cabinet 500 14px/1.15, uppercase, 1.4px tracking, `--ink-2` text
  (fix; source used 55% alpha), 8px gap to a 14px glossy dot. Dot colours
  rotate: blue #00abfa, red #fa0000, lime #98db13, magenta #fa00dd.
- Section head: `display: flex; justify-content: space-between; gap: 32px;
  margin-bottom: 45px`. Left block 295px wide, column gap 8px: eyebrow and
  `.h24` title. Right block 371px wide, gap 14px: 16px body pitch and a primary
  CTA. Stacks into one column at 900px. Use this pair on every home section;
  it is the rhythm of the page.

### Chips, tags, stickers
- Chip (process / meta): 12px Helvetica 400, padding 6px 10px, pill,
  `--img` background, `--ink-2` text.
- Tag (services, case points): 14px Cabinet 500, padding 8px 16px, pill,
  card background and `--line` ring, or blue 9% tint for feature points.
- Sticker: 38px pill, 14px Helvetica 500, solid signal colour, glass inset,
  rotate -7 to +13deg, `translate(-50%, -50%)` in an absolute layer over the
  card. Text colour comes from the per-fill mapping in `tokens.md`: ink on
  #19a53c, #faaf00 and #0eb6a2, white on #d51c1c, #0c64df and #d10ba3. White
  fails on the three light fills. 4 to 6 words, sentence case, first person.
  Drift gently; never let a sticker cover copy or a control. On touch or
  reduced motion, keep them static and still readable.

### Text helpers
- Links in prose: ink text with `text-decoration: underline;
  text-underline-offset: 3px; text-decoration-thickness: 1px`; on press or when
  a blue link is needed, use `--link` (#006aa3 light, #5fb3e8 dark), not
  `--blue-ink` (which is 4.35:1 on the light canvas).
- Inline code or file names never appear in this language; keep copy plain.
- Body emphasis: `<b>` 700 ink inside a 500 ink-2 paragraph.

## Cards and media

### Card 24
- `background: var(--card); border-radius: 24px; overflow: hidden`. No shadow
  in light; dark adds `inset 0 0 0 1px rgba(255,255,255,.05)`. Padding 28px for
  small cards, 36 to 56px for feature cards. Media inside uses radius 20px and
  `--img` background.
- Avoid turning every block into a card. The page alternates open sections
  (ruled lists, accordions on the canvas) with 2 to 4 feature cards.

### Feed shot card
- 229px wide, auto height; card radius 24.6px, padding 14px 9.7px, gap 8.8px.
- Top strip: 10.5px Helvetica, app icon 15.8px, name plus category.
- Image well: 228px tall, radius 17.6px, `object-fit: cover`, slow 0.8s scale.
- Bottom strip: heart, comment, bookmark micro-icons at 12.3px.
- Two columns 12px apart, cards inside each column 10.5px apart, scrolling
  opposite ways over 46s and 52s linear with a mask fading the top and bottom
  10%. Pause on hover/focus and disable under reduced motion.

### Playground card
- Mosaic of 2 to 3 per row with 12px gaps, 532px tall on the default 3-up, or
  aspect-driven via a weight variable. Radius 28px, padding 16px, column gap
  10px. Label above the image (14px Helvetica, meta ink), image well radius
  20px, footer line with owner name, role and a dot separator. Hover scales
  the image 1.04 over 1s. Focusable, opens a lightbox.

### Case shot
- Radius 28px (cover 32px), overflow hidden, `background: var(--img)`, 1px
  `#7f7f7f1f` ring, aspect-ratio driven. Hover scales the image 1.015. Caption
  below: 14px Helvetica meta ink, centred, 14px top margin.

## Content modules

### Selected work carousel
- Centre slide 816px wide by 596px tall at 1440 (the stylesheet fallback is
  547px; the script sets the slide height inline) with neighbouring slides
  peeking; rounded 24px, poster image or muted looping video with controls off.
- Controls below: dot rail on the left (140px by 45px, card pill, 8.8px dots,
  the active dot stretches to 59px and fills blue over 6s), pair of 38 to 44px
  circle arrow buttons on the right (ghost fill, line ring, ink icons).
- Drag to scrub with pointer events, snap, and keyboard left/right. Pause the
  timer on hover, focus and off-screen. Autoplay is optional; never autoplay
  video with sound. `aria-roledescription="carousel"` plus slide labels.

### Client logo wall
- Label 16px body ink-2 centred above two rows of 6 logos, centred, tight
  gaps. Logos are monochrome ink or brand colour, max 32px tall, with a name
  tooltip or visible alt. Hover restores brand colour; dark mode inverts dark
  wordmarks. Keep marks at their original proportions.
- Needs permission to show client marks. With no logos, use a plain sentence
  list instead of inventing marks.

### Process as reading (default variant)
- A 32px/1.45 sf paragraph inside a 24px card, padding 56px 40px; each step is
  an inline pill (15px Helvetica, coloured text, 10% colour tint background,
  18px icon, padding 6px 13px 6px 9px) followed by its sentence. Scroll
  highlights words from 18% ink to full ink using a clip-path reveal, and the
  current pill brightens from 45% to 100% opacity. Footer bar: 13px meta, 20px
  top border, a timeline range on the left and a short summary on the right
  (write your own, for example "Week 1 to week 8" and "Four steps, one thread").
- Alternative variants are a 5-column timeline with a dotted measure line and
  scroll-filled blue progress, a tabbed view, and an accordion. Keep one.
- On mobile, 24px text and no sticky behaviour; no scroll-pinned paragraphs
  that trap the page.

### Services accordion
- Rows separated by 1px `--line`. The services section overrides the generic
  accordion: button grid `1fr 32px`, padding 30px 0; header grid 92px plus 1fr:
  14px Helvetica number in ink-2 and 20px sf title. Hover shifts the title 6px;
  toggle is a 32px circle with a hairline ring and a plus that becomes a minus
  (180deg rotate, 0.45s). The bare `.acc` blocks use 34px toggles and 251px
  label columns; use the services values here.
- Expansion uses `grid-template-rows: 0fr` to `1fr` over 0.55s; body grid
  92px, 420px, 1fr, 32px: description (15px Cabinet ink-2), tag cloud (gap
  8px, staggered fade), empty fourth column. First row starts open.
- `aria-expanded` and `aria-controls` on the button, `role="region"` on the
  panel.

### FAQ accordion
- Same accordion mechanics, simpler: question 20px/1.3 sf with a 32px circle
  plus; closed questions sit at 78% opacity and rise to 100% on hover; answer
  is 16px/1.6 Cabinet in ink-2, max width 720px, padding 0 64px 28px 4px.
  `grid-template-rows` 0fr to 1fr over 0.5s. First question open.
- Entrance variant on the source tilts rows in on `rotateX(-75deg)`; use it
  once and disable under reduced motion.

### Built list
- Ordered rows with a hairline bottom. Desktop grid
  `64px minmax(0,.8fr) minmax(0,1.4fr) 150px 32px`, gap 28px, padding 28px 4px.
  Number 14px Helvetica meta, name 20px sf, description 15px Cabinet ink-2 max
  440px, meta right-aligned (type 14px Helvetica ink, year 13px meta,
  tabular), 38px circular arrow button at the end.
- Hover: a white rounded 16px panel grows 16px past each side, the name shifts
  6px, the arrow circle turns blue and its -45deg arrow rotates to 0.
  Focus-visible gets the same treatment. Mobile reorganises to a three-column
  header row with description and meta flowing below.
- Entrance: rows wipe in left to right via `clip-path` with a 140ms stagger.

### Testimonials: chat inbox (default variant)
- 24px card split into a 1px hairline: left list ("Messages", 15px sf) of
  contact rows, right thread. Contact row: 40px coloured initial avatar, name
  14.5px sf, company 12px Helvetica meta, one-line preview 13px meta, padding
  12px, radius 14px; selected row uses blue 10% tint. Right: 18px 26px header
  with avatar and company link, centred day pill, bubbles bottom-aligned.
- Bubble: 15px/1.5 Cabinet, padding 11px 15px, radius 20px with a 6px corner
  on the speaker's side, `--img` fill; incoming align left, outgoing ("mine")
  align right. **Fix the outgoing fill**: source uses #269dfd with white text;
  use `--blue-ink` so the text passes. Highlight key phrases with 700.
- Variants: Figma-style comment pins on a canvas (40px teardrop pin with a
  32px coloured initial circle, 16px comment card on click), a quote-card
  grid, and a swipe card deck. One variant per page; every variant must be
  keyboard/tap operable, not drag-only.

### Tools orbit
- 24px card, 571px tall at desktop (620px at 1120 and below). Centred heading
  497px wide: eyebrow plus a centred 32px statement (21px under 640). Dashed
  ellipse rings (`stroke #011a2642`, 1.2px, dash 3 6, dark #ffffff33) with
  56px tool tiles at desktop (42px under 640), radius 12px, white fill, 1px
  white border, soft shadow `0 12px 43px #ababab6b`, orbiting in groups. Orbit
  hover scales a tile 1.12.
- Tiles are decorative if the tools are already named in text; otherwise give
  each an accessible label. Stop the orbit on hover and under reduced motion.
- Alternatives in the source: a floating tile field (hover lifts 4px and
  scales 1.06, with name labels), a flow row or a tile grid. Do not animate
  more than two rings.

### Contact CTA card
- 24px card, grid `1fr 1.05fr`, gap 48px, padding 56px 56px 56px 64px;
  single column under 900px with 32px 22px padding.
- Left: eyebrow, headline `clamp(32px, 3.6vw, 48px)/1.08` with the first phrase
  dimmed at `color-mix(in srgb, var(--ink) 45%, transparent)`, 16px body max
  440px, primary and ghost buttons, an inline row with "Copy email" and a
  social link, then a 13px Helvetica line with a green live dot. Write your own
  fine print (for example "Replies within one business day") and keep it true
  for the real site.
- Right: the toy (see `motion.md`): a hanging ID badge dragged by a strap, or a
  sketch-to-interface canvas. One only. The toy must never obscure the CTA;
  hide it under 900px and provide a static poster when motion is reduced.

### Sticky-note wall (about page)
- Board: 24px radius, padding 14px, wood gradient in light
  (`#a06c42` to `#7a4c2b`) and dark (`#1b1a19` to `#0e0d0d`), soft inner stroke
  and deep shadow. Inner view: 12px radius, height `min(680px, 72vh)`, paper
  grain texture, cursor grab, drag to pan, zoom controls in a 40px pill dock
  (36px buttons: zoom out, label, zoom in, home, random, fullscreen).
- Notes: 6-colour palette, Caveat handwriting for body, note ink dark, tape
  strip at the top, slight rotation, pin. Dragging moves a note; a corner pull
  resizes; a heart toggles like. Keyboard alternatives for pan, zoom and note
  actions are required. No text smaller than 14px.
- Infinite canvases need a hard reset ("back to the middle") and must not trap
  scroll or focus.

### Share sheet, lightbox, toast
- Share sheet: modal card 28px radius, preview thumbnail plus title and tags,
  five options with 52px brand-tinted icon circles (46px under 640), copy link
  row with URL and primary button. Close button is a plus rotated 45deg. Focus
  trap and Esc.
- Lightbox: fixed backdrop, centred figure, 44px close circle, caption below.
- Toast: pill or 16px card, bottom centre, `role="status"`; auto-dismiss after
  3 to 5s; never for errors that need action.

### Intro loader (optional)
- Full-screen `--bg`; 3D spiral of work tiles (108x140px, 9px radius, image
  inside, soft shadow) twisting as they appear; big tabular counter 64 to
  120px, 600, -0.05em, `1%` with the sign smaller at 50% opacity; then the
  name reveal: a 22 to 34px two-line statement and a 13px role line; then
  dive out. A 14px skip hint sits at the bottom centre after 1.2s.
- Only once per session, capped at about 2.5s, skipped on any input, disabled
  for reduced motion, and never on inner pages. The page must be readable with
  JavaScript off.

### About facts list
- Definition list with 1px top and bottom rules; each row has a 14px Helvetica
  label with an 18px icon at the left (meta ink) and a 16px Cabinet value.
  Rows stack cleanly on mobile; values are 1 to 2 lines.
- Photo: tall rounded 24px portrait with the caption in a translucent pill
  over the bottom-left, 13px Helvetica, dark-mode tint included.

### Case-study blocks
- Reading progress: fixed 3px bar at the top, `--blue` fill, scaled by scroll;
  hidden when reduced motion is on but the page position still works.
- Case page: main padding-top 120px at 1440 (stylesheet base 140px).
- Hero: max-width 880px; breadcrumb 13px meta; kicker 14px Helvetica uppercase
  with a blue bold number; title clamp(44px, 7vw, 88px)/1; lead
  clamp(17px, 1.6vw, 20px)/1.55 Cabinet ink-2, max 680px; cover shot margin-top
  56px.
- Facts: 3-column grid, gap 24px 32px, padding 28px 0, 1px rules top and
  bottom. `dt` 14px Helvetica uppercase meta ink; `dd` 17px sf ink.
- Sections: margin-top 140 to 150px; kicker 14px Helvetica uppercase meta with
  a blue step bold; `h2` clamp(28px, 3.2vw, 40px)/1.12; paragraph 17px/1.65
  Cabinet ink-2 max 700px.
- Goal cards: 3 columns, 16px gap, padding 28px; number 14px Helvetica blue,
  title 20px sf, text 15px/1.55 Cabinet ink-2.
- Loop pills: 50px pills, card fill, 1px line ring, 15px Cabinet, joined by
  18px arrows in meta ink.
- Point chips: 50px pills, blue 9% tint, 15px Cabinet. Swatches: 5 columns,
  14px gap, swatch plus token name and value.
- Long pages: every image has intrinsic dimensions and lazy loading; every
  video has a poster and reduced-motion fallback.

## States and responsive

| Breakpoint | Behaviour |
|---|---|
| <=1240 | hide the fixed ruler rails |
| <=1120 | hero columns 592/440; right blocks narrow; still 2-up |
| <=900 | nav collapses to burger and sheet; single column; heads stack; section padding 360 to 200 (the live divider class renders 240); playground 2-up then 1-up; facts stack; badge toy hidden |
| <=767 | hero display 28px / 1.18 / -0.4px; mobile feed |
| <=640 | display 32px, h32 24px, h24 24px; buttons stay 44px tall; playground 1-up 440px tall; steps vertical |

Interactive states to cover everywhere: hover (only where pointer is fine),
`:focus-visible` (2px #0079b8, 4px offset), `:active` (scale .96 for buttons,
.95 for chips), disabled (opacity .5, no pointer), loading (skeleton matching
the final card shape, not a spinner), empty (a clear sentence and next action),
error (plain sentence with a retry, never colour alone), and reduced motion.

## Pitfalls
- Do not stack the toys: one of badge, loader, wall, signature, orbit.
- Do not make cards float with heavy shadows in light mode; the surface is flat.
- Do not use small 4 to 8px radii for cards or buttons (pills are 50px, cards
  24 to 28px, media wells 20px), pure black text (#000000 only on source
  display; use ink), or a third font family.
- Do not use white text on #00abfa, #0096dd, #269dfd or the light sticker fills
  (#faaf00, #0eb6a2, #19a53c); use `--blue-ink` for button fills and ink
  #011a26 for text on the light stickers.
- Do not copy the source's icons, photos, videos, logos or client names.
