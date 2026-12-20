# Grid and layout canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `better-layout`, `better-accessibility` and `design-canon`.

## Josef Müller-Brockmann - Grid Systems in Graphic Design (Niggli, 1981)

- **Idea.** A grid is an ordering system for a job, never decoration. Field height equals a whole
  number of text lines; gutters are one or more lines, usually one empty line.
- **Source rules.** Worked example: a 57-line column split into 4 fields is (57 - 3) / 4 = 13.5,
  rounded to 13 lines; 4 x 13 + 3 = 55 lines. First line starts at the field top, the last sits on
  the bottom limit. The book shows 8 to 32 field grids; its own A4 examples use a 32-field grid with
  a small set of sizes for titles, text and captions (use the cited text for the typographic
  settings). Columns hold 7 to 10 words at a 30 to 35cm reading distance. Leading and vertical
  intrusions stay in whole-line multiples. Margins are never equal; use a mathematical ratio. Fewer
  image sizes make a quieter page. Reconceive the grid for every job.
- **Screen.** A responsive 12-column CSS grid, a 4px or 8px base unit, leading and spacing in
  multiples of the base. Keep asymmetric tension without making mobile margins unsafe.
- **Misuse.** Fixed A4 fields, one-line gutters and print baseline grids forced onto reflow, zoom
  and user font scaling; a visible grid as decoration.
- **Not for screens.** Ciceros, paper stock, trimming tolerances, exhibition grids.

## Massimo Vignelli - NYC subway map (1972) and the Vignelli Canon (2010)

- **Idea.** Information belongs at the point of decision ("Never before. Never after."); signs fall
  into three classes: identification, directional and informational. The 1972 diagram map was
  praised by designers but riders could not relate it to street geography; a committee replaced it
  on 25 June 1979 with a geographic-hybrid map.
- **Source rules.** NYCTA Graphics Standards Manual (Unimark, 1970): modular plates 1, 2, 4 or 8ft
  wide x 1ft high; 1x1 identification/discs, 2x1 informational, 4x1 directional, 8x1 identification;
  word space equals half the capital height; directional signs at most 2 lines, informational at
  most 6; a 1 x 1ft blank module separates direction changes. The Canon: 2 to 6 columns; gutters
  ideally one line of type; type size by column width (8/9 up to 70mm, 12/13 up to 140mm, 16/18
  larger); at most 2 sizes per sign page (a sign rule, not a screen cap), heading about 2x body or
  the same size bold; flush left, justification is "fundamentally contrived"; four basic faces; one
  line above and zero below headings, or two above and one below; rulers 2pt major, 0.5 to 1pt
  minor.
- **Screen.** Map sign plates to component spans (1, 2, 4, 8 columns); limit label lines; use colour
  semantically; test maps and spatial data against the user's mental model and offer geographic and
  schematic views.
- **Misuse.** Physical sign modules on fluid screens; abstraction that deletes context users need;
  two-size pages where a dashboard needs a denser scale.
- **Not for screens.** Fabrication, clearance, PMS matching, porcelain signs.

## SBB CFF FFS - signage and Lyne design system (current v5.16)

- **Idea.** The 1978 commission to Müller-Brockmann and Co produced a Helvetica-based station
  system: simple grid, pictograms, arrows, track numbers, language-light. The current Lyne design
  system states 8 UX principles including recognisable, reduced and self-explanatory.
- **Source tokens.** Font stack `SBB, Inter, Helvetica Neue, Helvetica, Arial, sans-serif`; scale
  12, 13, 14, 16, 18, 20, 24, 32, 40, 48, 56, 64px; letter spacing 0 for headings, 0.03em text;
  line-height 1.4 headings, 1.75 text. Breakpoints 0 to 599, 600 to 1023, 1024 to 1439, 1440 to
  2579px; columns 4, 8, 12, 16; gutters 16, 24, 32, 32px; offsets 20, 48, 64, 120px. Spacing is a
  4px base from 4 to 120px; border widths 1 to 4px; radii 2 to 32px. Colours: red #EB0000, midnight
  #151515, milk #F6F6F6, cloud #E5E5E5; light, dark, off-brand and safety themes; guideline colour
  ratio 60/25/10/5.
- **Screen.** Treat the 4px base, 4/8/12/16 columns, explicit breakpoints and semantic tokens as a
  modern reference, not SBB branding.
- **Misuse.** Copying the proprietary font or red; using all 12 sizes or 1.75 line-height
  everywhere; treating 60/25/10/5 as law.
- **Not for screens.** Railway pictograms, logo geometry, the signage manual.

## Paul Rand - form and function (Thoughts on Design, 1947; A Designer's Art, 1985; Object Lessons, 1993)

- **Idea.** "Visual communications of any kind... should be seen as the embodiment of form and
  function: the integration of the beautiful and the useful." Judge work on utility, beauty and
  appropriateness, not function alone. Keep a mark's basic form constant and vary context and
  treatment.
- **Source rules.** IBM's 13-bar logo served plain legal documents; 8 bars is usual, chosen by
  reproduction method; grey approximates 13 bars; stripes draw attention and suggest speed. Design
  is problem-solving, not batches of speculative options; originality is a product, not an
  intention.
- **Screen.** Keep one mark's core form with small-size and single-colour variants; judge components
  on utility, beauty and appropriateness; present one reasoned option, not a menu.
- **Misuse.** "Form follows function" as an excuse for plain or ugly UI; endless logo refreshes;
  ignoring play, wit and beauty.
- **Not for screens.** The 1952 ad layouts and IBM's corporate specifics.

## Contradictions worth keeping

- Müller-Brockmann demands a grid for each job; Vignelli's Canon fixes one grid per document and two
  type sizes. Prefer the job-specific grid for responsive products and keep Vignelli's sign
  discipline for labels.
- Vignelli's 1972 map failed on orientation. A clear system still fails if it drops the context the
  user depends on.
- Rand rejects a universal formula and gives beauty more weight than the grid.

## Sources (accessed 2026-12-20)

- Müller-Brockmann: https://www.typotheque.com/books/grid-systems-in-graphic-design ;
  https://archive.org/stream/GridSystemsInGraphicDesignJosefMullerBrockmann/Grid+systems+in+graphic+design+-+Josef+Muller-Brockmann_djvu.txt
- Vignelli:
  https://www.rit.edu/vignellicenter/sites/rit.edu.vignellicenter/files/documents/The%20Vignelli%20Canon.pdf
  ; https://archive.org/stream/nycta-gs-manual/NYCTA%20GS%20Manual_djvu.txt ;
  https://www.nytimes.com/2012/08/06/arts/design/the-subway-map-that-rattled-new-yorkers.html
- SBB: https://digital.sbb.ch/en/design-system/lyne/design-tokens/typography/ ;
  https://digital.sbb.ch/en/design-system/lyne/design-tokens/grid/ ;
  https://digital.sbb.ch/en/foundation/colors/base-colors/
- Rand: https://www.paulrand.design/writing/articles/1993-object-lessons.html ;
  https://www.paulrand.design/writing/books/a-designers-art.html
