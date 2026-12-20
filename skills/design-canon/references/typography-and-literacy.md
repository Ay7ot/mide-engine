# Typography, visual literacy and systems canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `better-typography`, `better-accessibility` and `design-canon`.

## Robert Bringhurst - The Elements of Typographic Style (Hartley & Marks; first edition 1992, current v4.0 2012)

- **Idea.** Typography is the craft of arranging language; rhythm, measure, scale and texture matter
  more than ornament. Print-focused; v4.0 still barely covers the web.
- **Source rules.** Measure 45 to 75 characters in a single column (66 is widely regarded as ideal),
  40 to 50 in multi-column settings; justified English needs at least about 40, ragged goes below
  30, and over 75 to 80 is too long for continuous reading. Routine leading 9/11, 10/12, 11/13,
  12/15; longer measures, dark faces and sans serifs need more. Vertical intrusions are multiples of
  the leading (11/13 gives 13, 26, 39). Compose with a modest set of related intervals, for example
  6, 7, 8, 9, 10, 11, 12, 14, 16, 18, 21, 24, 36pt; one size can suffice. Word space about 1/4 em;
  justified range 1/5 to 1/2 em, aim for 1/3. Track caps and small caps 5 to 10 percent, display
  caps 5 to 100 percent by pair; never letterspace lowercase without reason. One hierarchy device is
  enough. Modular scales may use Fibonacci 5-8-13-21 or 6-8-10-13-16-21, or the golden section
  1:1.618.
- **Screen.** Body measure 60 to 75ch, body line-height 1.5 to 1.6 and headings near 1.1
  (`better-typography` owns the final tokens), a 5 to 7 step scale, spacing on a 4px or 8px rhythm,
  left alignment.
- **Misuse.** Applying 66ch to dashboards and tables; print 1.2 leading on screens; treating the
  golden ratio as a UI law.
- **Not for screens.** Book page proportions, print hyphenation and page breaks.

## Donis A. Dondis - A Primer of Visual Literacy (MIT Press, 1973)

- **Idea.** Visual literacy is learnable: composition has a syntax, and every message takes a
  position on a set of visual polarities. A grammar, not a numeric manual.
- **Source elements.** Dot, line, shape, direction, tone, colour, texture, scale, dimension,
  movement.
- **Source polarities.** Harmony/contrast, balance/instability, symmetry/asymmetry,
  regularity/irregularity, simplicity/complexity, unity/fragmentation, economy/intricacy,
  understatement/exaggeration, predictability/spontaneity, stasis/activeness, subtlety/boldness,
  neutrality/accent, opacity/transparency, consistency/variation, accuracy/distortion,
  flatness/depth, singularity/juxtaposition, sequentiality/randomness, diffusion/sharpness,
  repetition/episodicity. Instability can be intentional; balance is not automatically good.
- **Screen.** Audit the UI's element vocabulary; give each component a contrast, balance and economy
  role; use contrast for hierarchy and asymmetry for emphasis; squint-test the composition.
- **Misuse.** Treating the polarities as a checklist; ignoring accessibility or reading order;
  equating visual literacy with taste.
- **Not for screens.** The 1973 photo, film and print examples and fine-art style taxonomy.

## Kenya Hara - Designing Design (Lars Müller, 2007)

- **Idea.** Design starts from problems shared in society, not self-expression. Re-design makes the
  familiar unknown; ex-formation makes things unknown to reveal how little we know. White is an
  empty container that receives meaning and gives the user freedom, not a colour or a Western
  simplicity. Sensory design addresses all senses. MUJI: "nothing, yet everything", "this will do"
  rather than "this is what I want".
- **Source rules.** The book gives principles, not measurements. Start from a shared problem; make
  the familiar unfamiliar through re-design; give the user an empty container rather than a fixed
  message; design for all senses; ask ex-formation questions that reveal what is unknown; prefer
  "this will do" over appetite-driven segmentation.
- **Screen.** Whitespace is a functional container; remove explanatory chrome; design empty states
  as receptivity; offer multi-sensory feedback with an opt-out; avoid over-specifying what the user
  can decide.
- **Misuse.** Using emptiness to excuse low contrast, missing labels or blank screens; copying
  MUJI's look without its system; Zen clichés.
- **Not for screens.** Packaging and industrial production detail, exhibition curation.

## IBM - the Graphic Design Guide and the IBM Design Language / Carbon

- **Which artifact.** "IBM Graphic Design Guide" historically means the Paul Rand team's graphic
  standards binder, updated across the 1960s to 1987 and reissued in 2018 as *IBM Graphic Design
  Guide from 1969 to 1987*. It is not current IBM Design Language, though both express a systematic
  identity.
- **Idea.** A corporate identity is one coherent system across grid, type, colour, icons and motion,
  not a collection of unrelated parts.
- **Source rules (current official docs).** 2x Grid: 8px mini unit; 4, 8, 16 columns at 320, 672,
  1056, 1312 and 1584px; 16px padding; margins 0, 16, 16, 16, 24px; spacing 1x, 2x, 3x, 4x, 6x, 8x,
  10x, 12x. Carbon spacing tokens 2, 4, 8, 12, 16, 24, 32, 40, 48, 64, 80, 96, 160px. IBM Plex scale
  from a 12px baseline: 12, 14, 16, 18, 20, 24, 28, 32, 36, 42, 48, 54, 60, 68, 76, 84, 92px;
  productive and expressive sets; weights 300/400/600; sentence case, flush left, no justification,
  curly quotes, minimal styles. Colour: 10 families x 10 grades, neutral gray dominant, core blue for primary
  actions; contrast 4.5:1 below 24px and 3:1 at or above 24px and for graphics; never colour alone.
  Icons: 32x32 grid, 2px padding, 2px stroke, 2px corner radius, 45 and 15 degree angles. Motion
  tokens 70, 110, 150, 240, 400, 700ms; productive cubic-bezier(0.2, 0, 0.38, 0.9), expressive (0.4,
  0.14, 0.3, 1); micro-interactions 90 to 120ms; reduced-motion alternative.
- **Screen.** Use the 2x grid and Carbon spacing tokens as the default scale; the Plex type scale
  for role sizes; the 4.5:1 and 3:1 contrast floors; the 32x32 icon grid; and the motion tokens with
  a reduced-motion alternative. Do not copy IBM's brand blue or run 16 columns on mobile.
- **Misuse.** Turning 8px into absolutism (2 and 4px tokens exist); 16 columns on mobile; copying
  IBM blue for another brand; over-animation; using the Rand-era print binder as a UI spec.
- **Not for screens.** 1960s to 1980s envelope, signage and logo governance.

## Contradictions worth keeping

- Bringhurst and IBM are prescriptive; Dondis is descriptive and relative; Hara resists rigid
  systems. Use IBM's numbers for defaults, Dondis for composition, Hara for restraint.
- Hara's white conflicts with literal low contrast. Emptiness never buys a contrast failure.

## Sources (accessed 2026-12-20)

- Bringhurst:
  https://typographica.org/typography-books/the-elements-of-typographic-style-4th-edition ;
  https://archive.org/stream/the-elements-of-typographic-style-robert-bringhurst-z-lib.org/The%20Elements%20of%20Typographic%20Style%20%28Robert%20Bringhurst%29%20%28z-lib.org%29_djvu.txt
- Dondis: https://openlibrary.org/books/OL15484181M ; https://eric.ed.gov/?id=ED082518
- Hara: https://lars-mueller-publishers.com/designing-design ;
  https://lars-mueller-publishers.com/white
- IBM: https://www.ibm.com/design/language/2x-grid ;
  https://www.ibm.com/design/language/typography/type-scale ;
  https://www.ibm.com/design/language/color ;
  https://carbondesignsystem.com/elements/spacing/overview/ ;
  https://paulrand.design/life/books-articles/books/2018-ibm-graphic-standards-manual-reprint.html
