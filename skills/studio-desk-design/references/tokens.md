# Tokens: mercyasuquo.com design language

Observed on the live site on 2026-12-27 (1440 and 390 px, light and dark,
computed styles in Chromium). Values marked **fix** are accessible
replacements for source values that fail contrast at body sizes. The starter
file is `tokens.css`.

## Colour roles

| Role | Light | Dark | Use |
|---|---|---|---|
| Canvas `--bg` | #f5f5f5 | #0b0d0e | page, section gaps, loader, timer tracks |
| Card `--card` | #ffffff | #111416 | cards, control docks, dots rail, pins |
| Media `--img` | #f5f5f5 | #171b1d | image wells, chips, note backgrounds |
| Ink `--ink` | #011a26 | #f1f5f7 | headings, primary text, icons, active nav |
| Ink 2 `--ink-2` | #465a63 | #c5ced2 | body copy, descriptions, safe eyebrow text |
| Muted `--muted` | #92a0a6 | #6c797f | decoration only (2.47:1 light, 4.34:1 dark) |
| Nav `--nav` | #80838b | #8f979c | source inactive links (3.48:1 light; prefer ink-2) |
| Eyebrow | rgba(70,90,99,.55) | rgba(165,178,184,.6) | source value; use ink-2 text with the dot |
| Ghost `--ghost` | #ededed | #1b1f21 | ghost buttons, burger, circular hover fills |
| Line `--line` | rgba(153,153,153,.2) | rgba(255,255,255,.08) | hairlines, dividers, input borders |
| Hatch `--hatch` | rgba(1,26,38,.07) | rgba(255,255,255,.06) | rail borders, frame ticks |
| Tile `--tile` | rgba(245,245,245,.33) | rgba(255,255,255,.03) | translucent tiles |
| Signal blue `--blue` | #00abfa | #00abfa | dots, progress fill, active timer, highlights |
| Blue press `--blue-d` | #0096dd | #0096dd | source hover fill (fails with white; use --blue-ink-hover) |
| **Fix** `--blue-ink` | #0079b8 | #0079b8 | primary fill with white text and focus ring (4.74:1 with white); not link text on the canvas (4.35:1 light, 4.11:1 dark) |
| **Fix** `--blue-ink-hover` | #006aa3 | #006aa3 | hover and active fill |
| **Fix** `--link` | #006aa3 | #5fb3e8 | blue link text and press state (5.36:1 on light canvas, 5.85:1 on white; 8.44:1 on dark canvas, 8.01:1 on dark card) |
| Meta grey `--meta` | #9fa2b1 | #9fa2b1 | small meta decoration only (2.33:1 light) |
| **Fix** `--meta-ink` | #5f6a70 | #9fa2b1 | labels, dates, counts (5.09:1 light, 7.68:1 dark) |

Rules: no gradients on surfaces; only the primary button gets a cursor-following
radial highlight (120 by 60 px, white 35%, fading to transparent). Dark mode is
the same layout with the token block flipped on `:root[data-theme="dark"]`; dark
cards get an inset 1px rgba(255,255,255,.05) ring instead of a shadow.

### Signal palette

- **Eyebrow dots:** blue #00abfa, red #fa0000, lime #98db13, magenta #fa00dd.
  14px circle; glossy bead via `inset 0 -3.5px 3px rgba(0,0,0,.18)` and
  `inset 0 3px 3px rgba(255,255,255,.45)`. Rotate the colour per section; the
  label stays ink-2.
- **Stickers:** 38px tall pill, 14px Helvetica 500, 0 16px padding, glass inset
  rim and top gloss, rotated between -7 and +13 degrees, in their own absolute
  layer. Choose the text colour per fill; white fails on the three light fills:

  | Fill | Text | Ratio |
  |---|---|---|
  | #d51c1c | #ffffff | 5.23 |
  | #19a53c | #011a26 (ink) | 5.51 (white is 3.24, fails) |
  | #0c64df | #ffffff | 5.38 |
  | #faaf00 | #011a26 (ink) | 9.51 (white is 1.88, fails) |
  | #0eb6a2 | #011a26 (ink) | 6.99 (white is 2.55, fails) |
  | #d10ba3 | #ffffff | 4.90 |

  The starter tokens are `--sticker-1` to `--sticker-6` with matching
  `--sticker-N-text` values.
- **Soft tags:** background `color-mix(in srgb, var(--blue) 9%, transparent)`
  with ink text, or `--img` with ink-2. Carousel active dot: 59px wide, blue at
  25% mixed into the card colour over a blue fill. Filter active pill: solid
  `--blue` background. Hover halo: blue at 12%, scaled from 0.4 to 1.
- **Wall notes:** #ffe57a, #ffb7d5, #a9dcff, #c6ef9a, #ffc58f, #d9c6ff; dark
  #dcc45e, #d895b2, #84b6da, #9dc775, #d99f6e, #b09fd9. Note ink #2a2622 light,
  #1d1a17 dark. Handwritten text only in Caveat.

## Typography

| Family | Import | Fallback | Use |
|---|---|---|---|
| SF Pro Display `--sf` | system only | -apple-system, Inter, Helvetica Neue | brand, display, headings, card titles |
| Cabinet Grotesk `--cab` | Fontshare, 500 and 700 | Inter | body default, buttons, leads, answers, eyebrow |
| Helvetica Neue `--hel` | system only | Helvetica, Inter, Arial | tiny meta, chips, counts, captions, footer |
| Caveat `--hand` | Google Fonts, 500 to 700 | Bradley Hand, cursive | sticky notes, handwritten annotations only |

Scale (desktop; mobile under 640 unless noted):

| Role | Family | Size / line-height / tracking | Weight |
|---|---|---|---|
| Brand | sf | 20 / 1.4 / -0.8px | 700 |
| Display | sf | 40 / 1.15 / no tracking; 32 under 640 | 500 |
| Hero display | sf | 40 / 1.15 / no tracking; 28 / 1.18 / -0.4px under 767 | 500 |
| Section title `.h24` | sf | 28 / 1.15 / -0.56px; 24 / -0.48px under 640 | 500 |
| Statement `.h32` | sf | 32 / 1.24 / -0.64px; 24 under 640 | 500 |
| CTA headline | sf | clamp(32px, 3.6vw, 48px) / 1.08 / -0.04em | 500 |
| Case title | sf | clamp(44px, 7vw, 88px) / 1 / -0.045em | 500 |
| Case section head | sf | clamp(28px, 3.2vw, 40px) / 1.12 / -0.035em | 500 |
| Card, FAQ, row title | sf | 20 / 1.15 / -0.4px | 500 |
| Lead and body | cab | 16 / 1.5 / -0.32px | 500 |
| Answer, description | cab | 15 to 16 / 1.55 to 1.6 / -0.3px | 400 to 500 |
| Button | cab | 16 / 1.4 / -0.64px | 500 |
| Eyebrow | cab | 14 / 1.15 / 1.4px, uppercase | 500 |
| Meta label, count | hel | 12 to 14 / 1 to 1.4 / -0.28px | 400 to 500 |
| Loader counter | sf | clamp(64px, 11vw, 120px) / 1 / -0.05em, tabular | 600 |
| Sheet link | sf | 22 / 1.2 / -0.4px | 500 |

Notes: headings are tight (negative tracking) and weight 500, never 700, except
the brand. Body copy is ink-2 at weight 500, not 400. Emphasis inside a lead
is bold 700 ink. Numbers on rules, counters and timelines use
`font-variant-numeric: tabular-nums`. Import list: Cabinet Grotesk 500, 700;
Inter 400, 500, 600; Caveat 500, 600, 700 when notes are used.

## Layout

| Item | Value |
|---|---|
| Wrap | `min(1080px, 100% - 48px)`; nav and hero `min(1072px, 100% - 48px)` |
| Hero | padding-top 155px (130 mobile), min-height 924px, grid 495px / 493px, gap 40px |
| Hero feed | two 229px columns, 769px tall, 12px gap, 10.5px card gap, opposite directions |
| Section rhythm | padding-top 360px desktop; 200px at 900px and below in the stylesheet (the live site adds `.has-divider`, which renders 240px) |
| Section head | left eyebrow block 295px, right pitch 371px, gap 32px, margin-bottom 45px; stacks at 900px |
| Nav | fixed, 104px inner height, 72px once stuck; 3 columns `1fr auto 1fr`; right cluster gap 32px (10px under 900); sheet links 22px |
| Breakpoints | 1240 (hide rails), 1120 (hero 592/440), 900 (single column, heads stack, nav collapses), 767 (hero display, mobile feed), 640 (mobile type) |
| Case page | hero padding-top 120px at 1440 (stylesheet base 140px), cover margin-top 56px, sections margin-top 140 to 150px, facts 3 columns |
| Grid gaps | 12px for the playground mosaic; 16px for goal cards; 24px for process steps |
| Motion | standard `cubic-bezier(.22, 1, .36, 1)`; pop `cubic-bezier(.34, 1.56, .64, 1)`; details in `motion.md` |

## Radius, depth, layers

| Token | Value | Use |
|---|---|---|
| Pill | 50px | buttons, chips, stickers, filter dock, timer |
| Card | 24px | standard cards, media, wall board |
| Large card | 28px | playground cards, case cover shots |
| Sheet top | 40px, settles to 28px when in view | section dividers when the sheet variant is used |
| Media well | 20px | image wells inside cards (17.5px inside the small feed card) |
| Small | 16px | hover row panels, modal cards, pins |
| Comment pin | `50% 50% 50% 4px` | Figma-style testimonial markers |
| Glass inset | `inset 0 0 0 1px rgba(255,255,255,.25), inset 0 4px 4px rgba(255,255,255,.25)` | primary button and stickers only |
| Bead | see signal palette | eyebrow dots |
| Float shadow | `0 24px 50px -28px rgba(1,26,38,.45)` | floating cards, pins, docks |
| Dock shadow | `0 10px 26px -10px rgba(0,0,0,.45)` | filter and control docks |
| Hairline | 1px `--line`; hatch 1px `--hatch` | separators and ruler borders |

Layering observed in the stylesheet: rail 30, nav 50, lightbox 100, share sheet
110, toast 120, case progress bar 200, intro loader 10000 (inline style),
cursor 10005, wall zoom 10050, cursor above zoom 10070. Keep the scale ordered
and documented; nothing should need a `99999`.

## Contrast guardrails

Measured WCAG ratios on the source palette:

| Foreground on background | Ratio | Verdict |
|---|---|---|
| #011a26 on #f5f5f5 | 16.36 | AAA |
| #465a63 on #f5f5f5 | 6.64 | AA |
| #92a0a6 on #f5f5f5 | 2.47 | decoration only |
| #80838b on #f5f5f5 | 3.48 | too low for text; use ink-2 |
| #9fa2b1 on #f5f5f5 | 2.33 | decoration only |
| #ffffff on #00abfa | 2.56 | fails AA; use --blue-ink for button fills |
| #ffffff on #0096dd | 3.28 | fails AA at 16px; use --blue-ink |
| #ffffff on #0079b8 | 4.74 | AA for button text |
| #006aa3 on #f5f5f5 | 5.36 | AA link text on light canvas |
| #5fb3e8 on #0b0d0e | 8.44 | AA link text on dark canvas |
| #ffffff on #faaf00 | 1.88 | fails; use ink #011a26 (9.51) |
| #ffffff on #0eb6a2 | 2.55 | fails; use ink #011a26 (6.99) |
| #ffffff on #19a53c | 3.24 | fails; use ink #011a26 (5.51) |
| #f1f5f7 on #0b0d0e | 17.76 | AAA |
| #c5ced2 on #0b0d0e | 12.18 | AAA |
| #6c797f on #0b0d0e | 4.34 | decoration only |
| #9fa2b1 on #0b0d0e | 7.68 | AA |

When the design uses the original palette as a visual reference, keep the look
but apply the **fix** tokens: `--blue-ink` for button fills with white text,
`--link` for blue link text on the canvas and in dark mode, `--meta-ink` for
labels, per-fill sticker text from the table above, and `#0079b8` for the focus
ring (4.35:1 against the light canvas, 4.11:1 against the dark canvas, both
above the 3:1 non-text threshold). Never ship white 16px text on #00abfa,
#0096dd or the light sticker fills.

## Evidence

Pages inspected: home, about and one case-study route (structure and CSS only,
content is client-rendered). Stylesheet: `/assets/festive-Bm8T3TrT.css`
(236 KB), read 2026-12-27. Viewports: 1440x1000 and 390x844; light and dark
via `data-theme`. Computed values were read in headless Chromium; the site was
showing its seasonal overlay at the time of capture, which is not part of the
core token set.
