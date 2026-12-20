# Colour interaction canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `better-colors`, `better-accessibility` and `design-canon`.

## Josef Albers - Interaction of Color (Yale, 1963; 50th anniversary 2013; complete digital edition 2022)

- **Idea.** "In visual perception a color is almost never seen as it really is" and colour is "the
  most relative medium in art". A colour is defined by its neighbours, not its hex value. The book
  is a method of experiments, not a palette.
- **Source studies.** Ch. VI: one colour can appear as two. Ch. VII: two different colours can look
  alike; two colours can read as three or four. Ch. VIII: after-image and simultaneous contrast. Ch.
  XXII: vibration arises between contrasting hues at similar light intensity; not everyone sees it;
  Albers calls it aggressive and avoids it except as a "screaming effect in advertising". Ch. XXIII:
  equal light intensity can make adjacent boundaries "practically invisible... by the choice of
  color alone". Ch. XX Weber-Fechner: arithmetic steps do not give equal perceptual steps (his
  example: 1, 2, 4, 8, 16, 32, 64); build ramps perceptually. Ch. IX, XI, XV: transparency and
  intersecting colours. Ch. XXIV: colour systems are not the beginning; a generator is not
  validation. Calibration differs; relationships stay relatively constant.
- **Screen.** Define foreground/background pairs, not single swatches; test each pair on each
  surface and state (default, hover, selected, disabled). Build ramps in OKLCH or Lab, not equal
  arithmetic steps or equal opacity. Test overlays, scrims and elevation after compositing on real
  backgrounds; CSS alpha is not paper mixing. Never let hue alone carry meaning. Enforce 4.5:1 for
  normal text, 3:1 for large text and 3:1 for controls, focus rings and graphics. Vibration or
  vanishing boundaries are a defect in text and controls.
- **Misuse.** Using the plates as a palette source; copying vibration or vanishing boundaries;
  invoking relativity to waive WCAG; attributing the 1969 "one plus one equals three" slogan to the
  1963 book; treating pigment mixing as CSS alpha.
- **Not for screens.** Cut-paper and acetate exercises, silkscreen production, deliberate illusions
  and effects only some viewers see.

## Sanzo Wada - A Dictionary of Color Combinations (Haishoku Sōkan, 1933 to 1934; Seigensha reissue 2010, Vol. 2 2020)

- **Idea.** The unit of colour design is a small combination, not a single colour. The original six
  accordion volumes contain 348 combinations drawn from 159 colours (120 pairs, 120 trios, 108 quads
  across 1,032 slots, checked against two community datasets). The Seigensha reissue prints CMYK
  formulas and chips on every chart; Vol. 2 adds 72 seasonal combinations of 3 to 7 colours plus 161
  fashion, interior and graphic combinations.
- **Source caveats.** Names are historical Japanese and English trade names, many from Ridgway
  (1912); they are aliases, not definitions. Book values are ink formulas; screen hex is a community
  conversion and profiles disagree (a pink can be #ffb3f0 arithmetic or #f7c9d5 soft-proofed). No
  combination carries contrast ratios. The book contains no type, spacing, states or dark mode.
- **Screen.** Ship named 2 to 4 colour recipes (surface, accent, text, illustration) built on a
  constrained base palette, rather than isolated brand colours. Choose screen values deliberately
  and record provenance. Audit every recipe for contrast before using it for text, controls or
  focus. Use seasonal sets as theme accents, not semantic status colours.
- **Misuse.** Treating the combinations as accessible; copying community hex as exact; naive
  CMYK-to-RGB conversion; treating the book as a design system; reusing Seigensha scans.
- **Not for screens.** Print ink recipes, 1930s fashion context, seasonal naming, interaction,
  accessibility or dark-mode guidance.

## How they fit together

- Both make the combination the unit: Wada is a corpus, Albers a test method.
- Wada codifies a catalogue; Albers rejects starting from systems. Use Wada for recipes, Albers for
  checking them in context, WCAG for the floor.
- Albers' equal-lightness warning and WCAG's luminance ratios describe the same perception problem;
  neither grants an exemption for intentional vibration or vanishing boundaries in functional UI.

## Sources (accessed 2026-12-20)

- Albers: https://www.albersfoundation.org/alberses/teaching/interaction-of-color ;
  https://interactionofcolor.com/home-ioc ;
  https://attachments.are.na/22735648/bf168492df62ac832b2b49fa9b4a022e.pdf?1689825364=
- Wada: https://en.seigensha.com/books/978-4-86152-247-5/ ;
  https://en.seigensha.com/books/978-4-86152-772-2/ ; https://github.com/Bjoseph23/haishoku ;
  https://www.designlounge.live/wada ; https://wada.ask2a.com/about/
- WCAG: https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html ;
  https://www.w3.org/WAI/WCAG22/Understanding/non-text-contrast.html ;
  https://www.w3.org/TR/WCAG22/#use-of-color
