---
name: mercyasuquo-design
description: The mercyasuquo.com visual style: grey canvas, white squircle cards, electric blue pills, glossy dot eyebrows, ruler rails, stickers, Figma-desk details. Use when building a portfolio or personal site in this style. Not for dashboards, product UI, or documenting or extracting design systems.
metadata:
  audience: builder, architect, reviewer
  source: https://mercyasuquo.com
---
# Mercyasuquo Design

The design language of mercyasuquo.com, a one-designer portfolio: a calm grey
studio wall hung with white squircle cards, precise like a Figma canvas, and
playful like a desk of stickers. Use it as a style layer for a personal
portfolio or one-person studio site. It is not a component library and not a
licence to reuse the site's content.

## When to use
- Building or restyling a portfolio, personal site or one-person studio site in
  this visual language, or asked to "make it like mercyasuquo.com".
- Borrowing a part: the pill button, dot eyebrow, squircle card, ruler rails,
  card feed, sticker badges, comment-pin testimonials or ID-badge toy.
- Reviewing a page against this language.
- Not for: dashboards, admin or mobile app surfaces (`product-ui-design`),
  generic landing-page direction (`design-taste-frontend`, `frontend-design`),
  foundational rules (`design-canon`), documenting a design system
  (`create-design-md`) or an open extraction of a live site
  (`extract-design-system`).

## Source and limits
Observed on 2026-12-27 from the public site's HTML, shipped CSS bundle and
computed styles in a browser, at 1440 and 390 px, light and dark, across the
home page, the about page and one case study. Values are observed facts, not
the site's internal token names. This skill paraphrases the system and ships a
starter token set; it does not copy the stylesheet.

**What not to copy:** Mercy Asuquo's name, biography, likeness, logos, photos,
project shots, testimonials, case-study text, résumé or contact details, nor
the site's illustrations and icon files. Build the structure and the visual
system with your own words and assets. Cabinet Grotesk (Fontshare), Inter and
Caveat (Google Fonts) are freely usable; SF Pro and Helvetica Neue are system
fonts, never web-font files.

## Precedence
1. Project tokens, `DESIGN.md` and the existing design system win.
2. `design-canon` and the companion mechanics (`better-layout`,
   `better-typography`, `better-colors`, `better-ui`, `better-accessibility`,
   `animate`) own their domains and outrank this style layer.
3. This skill supplies the look, voice and signature components.
4. The accessibility guardrails below correct the source where it fails WCAG
   at body sizes.

## The read
Personal portfolio for a product designer who also builds. Vibe: warm-tech
studio desk, crafted rather than austere; density medium; motion medium-high
with one or two showpieces; design variance high inside a strict grid.
Signature rule: **calm surface, sharp details**. The page stays quiet (grey
canvas, white cards, lots of air) while small artifacts carry the personality
(glossy dots, rotated stickers, rulers, tabular counters).

## The five recognisable moves
1. **Canvas and cards.** `--bg` #f5f5f5 with pure white 24px squircle cards and
   20px inner media wells. No drop shadows or gradients on surfaces; hairline
   rules (rgba(153,153,153,.2)) separate sections, not boxes.
2. **Two working type voices plus a meta voice.** SF Pro Display (system SF,
   else Inter) for display and headings at weight 500; headings run tight,
   display runs untracked. Cabinet Grotesk 500 for body, buttons and answers;
   Helvetica Neue for tiny meta labels (12 to 14px). Caveat only for handwritten
   note moments.
3. **Pill or squircle.** Actions are 50px pills (16px Cabinet 500, 12px 16px
   padding, 4px gap, 14px arrow). Cards are 24px (large 28px), media wells
   20px, timers and counters pill-shaped. Cards and buttons never use small
   4 to 8px radii; only tiny inner tiles and tags do.
4. **Dot eyebrow and split section head.** A 14px uppercase tracked label in
   ink-2, preceded by a 14px glossy colour bead; opposite it a 371px pitch and
   the section CTA. The same pair repeats on every section.
5. **Desk furniture.** Figma ruler rails on both edges from 1240px up, hairline
   frame ticks, tabular numerals, a pointer name tag, and one physical toy per
   page (hanging ID badge, signature drawn by a pen, sticky-note wall, spinning
   loader). Pick one or two, not all of them.

## References
| File | Use for |
|---|---|
| `references/tokens.css` | copy-paste starter: light and dark properties, base type, button, card, eyebrow, focus |
| `references/tokens.md` | full role table, signal and sticker palettes, type scale, layout, radius, shadow, contrast numbers |
| `references/components.md` | shell, primitives, cards, content modules, case-study blocks, states, responsive rules |
| `references/motion.md` | easing, durations, reveals, micro-interactions, scroll-linked rulers, toys, reduced motion |
| `references/pages.md` | page map, section order, case-study outline, voice rules, seasonal skins, anti-patterns |

Core values: wrap 1080px (nav and hero 1072px), hero grid 495/493, nav 104px
shrinking to 72px on scroll, section top padding 360px (200px under 900px; the
live site's divider class renders 240px), breakpoints 1240, 1120, 900, 767,
640. Full dark theme by flipping one token block on `:root[data-theme="dark"]`.
Standard easing `cubic-bezier(.22,1,.36,1)`, pop easing
`cubic-bezier(.34,1.56,.64,1)`.

The starter `.display` is 40px, 32px under 640, and 28px in the hero under 767;
`.h24` is 28px, 24px under 640. The reference tables carry the same values.

## Accessibility guardrails (correct the source)
- **Blue button text fails.** White on #00abfa is 2.56:1. Use #0079b8 (4.74:1
  with white, `--blue-ink`) for button fills; hover #006aa3. Keep #00abfa for
  decorative dots, progress and highlights only. Focus ring: 2px #0079b8 with
  4px offset.
- **Blue link text needs its own token.** #0079b8 as text on the light canvas
  is 4.35:1 and on the dark canvas 4.11:1. Use `--link`: #006aa3 on light
  (5.36:1 on the canvas) and #5fb3e8 on dark (8.44:1). Prose links stay ink
  underlined until press.
- **Light sticker fills fail with white text.** White on #faaf00 is 1.88:1, on
  #0eb6a2 is 2.55:1 and on #19a53c is 3.24:1. Use ink #011a26 on those three
  (9.51:1, 6.99:1, 5.51:1); white is fine on #d51c1c (5.23:1), #0c64df (5.38:1)
  and #d10ba3 (4.90:1). Per-fill tokens are in `tokens.css`.
- **Meta greys fail.** #9fa2b1 on #f5f5f5 is 2.33:1 and #92a0a6 is 2.47:1.
  Use ink-2 (#465a63, 6.64:1) or #5f6a70 (5.09:1) for any label, date, role or
  eyebrow text; keep the pale greys for decoration. The 55% alpha eyebrow
  becomes ink-2 text with the colour only in the dot.
- **Colour never alone.** Dot, sticker and note colours are decoration; a
  label, text or icon carries the state. Sticker text stays sentence case and
  follows the per-fill contrast mapping above.
- Keep 44px hit areas (the 32 to 38px circles and the burger need padding),
  `aria-expanded` on accordions, labelled icon buttons, `aria-live` for toasts
  and counters, and a skip for the intro loader.
- Dark: #f1f5f7 on #0b0d0e is 17.76:1 and #c5ced2 is 12.18:1. Use ink-2 for
  text; muted #6c797f is 4.34:1, so decoration only.
- Honour `prefers-reduced-motion`: disable the loader dive, marquees, drift
  and scroll-linked motion; the page must read complete without JavaScript
  reveals.

## Build order
1. Tokens and type from `references/tokens.css`; light, dark, focus.
2. Shell: fixed nav, mobile sheet, footer, wrap and section rhythm.
3. Section skeleton with the eyebrow and split head, then the three to five
   sections that carry proof (work, services or process, one toy, contact).
4. Content modules from `references/components.md` with real copy and assets.
5. Motion from `references/motion.md`: base reveal first, then one signature
   toy, then micro-interactions. Respect reduced motion.
6. Verify at 1440, 900 and 390 in light and dark; check focus, contrast,
   keyboard and overflow. Load `better-accessibility` and `testing`.

## Checklist
- [ ] Grey canvas, white 24px cards, 20px media wells, hairline separators
- [ ] SF/Inter display plus Cabinet Grotesk body plus Helvetica meta, no extra families
- [ ] 50px pills with 14px arrows; glass inset on primary and stickers
- [ ] Dot eyebrow in ink-2 plus split section head on every section
- [ ] One signature toy or desk detail, not five
- [ ] Blue button fills, link blue, sticker text and meta greys adjusted for contrast; colour never the only cue
- [ ] Own copy and assets; no name, likeness or project content from the source
- [ ] Light and dark; 1440, 900, 390; keyboard, focus, reduced motion
- [ ] At most one loader and one ambient marquee; nothing blocks reading
