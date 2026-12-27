# Studio desk design language skill

- Status: Accepted
- Date: 2026-12-27
- Deciders: Mide lead
- Source: https://mercyasuquo.com, observed 2026-12-27 from the public HTML,
  shipped stylesheet `/assets/festive-Bm8T3TrT.css`, computed styles in
  headless Chromium at 1440 and 390 px (light and dark), and the live pages
  home, about and one case study. No source content or assets are copied.

## Context

The design skills cover generic directions (design-taste-frontend,
minimalist-ui, high-end-visual-design, product-ui-design, design-canon) and
extraction/documentation flows (extract-design-system, create-design-md), but
none captures a specific reference site's complete visual language: its
tokens, signature components, motion vocabulary, page order and voice. The
operator asked to turn the whole mercyasuquo.com site into a reusable design
skill so a builder can produce a portfolio or one-person studio site in that
language without re-deriving it from a live page.

## Decision

1. Add `studio-desk-design` at `skills/studio-desk-design/`:
   - `SKILL.md`: trigger, precedence, the read, five recognisable moves,
     accessibility corrections and build order.
   - `references/tokens.css`: starter light and dark tokens and primitives
     with accessible interactive blue and meta grey replacements.
   - `references/tokens.md`: colour roles, signal and sticker palettes, type
     scale, layout, radius, depth, contrast ratios, evidence.
   - `references/components.md`: nav, buttons, eyebrows, cards, carousel,
     feed, logo wall, process, accordions, lists, testimonials, tools,
     contact CTA, wall, case-study blocks, states, responsive rules.
   - `references/motion.md`: easing and durations, reveal system, micro and
     scroll-linked interactions, ambient loops, physical toys, loader,
     reduced-motion and performance rules.
   - `references/pages.md`: page map, home section order, about and case-study
     outlines, voice rules, variants, seasonal skins, anti-patterns.
2. Keep the skill as a style layer: project tokens, `design-canon` and the
   companion mechanics win on conflict. The site's observed failures are
   corrected in the skill: white on #00abfa (2.56:1) becomes #0079b8
   (4.74:1) for button fills and the focus ring; blue link text gets `--link`
   (#006aa3 light, #5fb3e8 dark, both above 4.5:1 on their surfaces); light
   sticker fills get ink text (#011a26 on #faaf00, #0eb6a2, #19a53c where
   white is 1.88 to 3.24:1); #9fa2b1 and #92a0a6 stay decorative, with ink-2
   or #5f6a70 for labels; the 55% eyebrow becomes ink-2 text with the colour
   in the dot.
3. State boundaries explicitly: no reuse of the person's name, biography,
   likeness, logos, photos, project shots, testimonials or contact details;
   fonts are limited to freely usable families (Cabinet Grotesk, Inter,
   Caveat) and system fonts; seasonal overlays and the intro loader are
   optional and removable.
4. List the skill in `docs/skills.md`, record this ADR and add tests in
   `tests/test_adapters.py`: description constraints, catalogue row, token
   and type consistency between `tokens.css` and `tokens.md`, computed
   contrast for every interactive and sticker pair, absence of copied source
   phrasing, and installation of the skill with its references in OpenCode
   and Claude.
5. No runtime, dependency, product code or agent-wiring change; the trigger
   is the skill description. Independent review on the branch caught the
   missing sticker and link contrast, an over-broad description and stale
   component numbers; all findings were fixed before merge.

## System design component check

Trigger: none. No runtime component, external or internal dependency, cache,
queue, background job, data store, public API or cross-service call is added.
The change is skill guidance, a starter stylesheet, documentation and tests.
System design pass: n/a.

## Alternatives

- **Publish only extracted tokens.** Rejected: the site's identity is in the
  eyebrow and section rhythm, pill geometry, desk details, motion and voice,
  not only in colour and type.
- **Copy the shipped stylesheet into the skill.** Rejected: copyright,
  maintenance drift and bloat; a paraphrased system with a starter token file
  and an explicit exclusions section is enough.
- **Fold it into `design-taste-frontend` or `frontend-design`.** Rejected:
  those are generic directions; a named site study needs its own trigger and
  must not turn the generic skills into a fan site list.
- **Warn only about the source's low contrast.** Rejected: a builder copying
  the palette would ship inaccessible buttons. The skill ships accessible
  fix tokens and states the measured ratios.

## Risks

- The site can change after the observed date; tokens and screenshots carry
  the date and the evidence section names what was read.
- A builder could copy the person's content or likeness; the skill states the
  exclusions in the body, and the review checklist repeats them.
- Site-specific skills can be over-applied to product surfaces; the
  description and When to use route dashboards and product UI to
  `product-ui-design`.
- The source's motion is dense; the skill caps ambient motion and treats the
  toys as optional so the result stays readable and passes reduced motion.
