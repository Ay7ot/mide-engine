# Craft and material canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `better-ui`, `animate`, `better-accessibility` and
`design-canon`.

## Dieter Rams - Braun work and the ten principles

- **Idea.** Good design is innovative, useful, aesthetic, understandable, unobtrusive, honest,
  long-lasting, thorough, environmentally friendly and "as little design as possible" ("Less, but
  better").
- **Source details.** Braun SK4 (1956/57) moved controls to the top under a fold-back clear Perspex
  hood; buttons, switches and dials were reduced to a minimum and arranged in an orderly manner.
  Colour was functional: white and grey cases, with the controls carrying the colour (grey controls
  with a green on/off switch on TS45-era units). ET66 calculator (1987): gloss black main keys,
  brown and muted green function keys, bright green and red on/off, yellow equals key, convex
  buttons.
- **Screen.** Neutral chrome; saturation spent on one semantic role; predictable control positions;
  labels or icons so colour is never the sole signal.
- **Misuse.** Rams as beige minimalism or stripping needed state cues; literal hardware dials.
- **Not for screens.** Enclosure, materials, furniture and exact Braun colours as tokens.

## Susan Kare - original Macintosh icons

- **Idea.** Work the constraint. Icons are 1-bit bitmaps on 16x16 and 32x32 grids (32x32 = 1024
  squares). Test recognition with real people: a pouring paint can beat a paint roller for MacPaint
  fill; the Command symbol came from a Swedish campground sign. Concrete subjects are easier than
  abstract concepts; extra detail dates. Good icons are instantly recognisable or easy to remember;
  warmth humanised the system (Happy Mac, the bomb).
- **Screen.** Explicit 16/24/32px icon grids with pixel-snapped strokes; test unlabelled
  recognition; one strong concept per icon; avoid words and puns for international use; warmth and
  humour in empty states and first-run moments.
- **Misuse.** Pixel-art nostalgia; shrinking complex logos; abstract icons that need a legend.
- **Not for screens.** 1-bit and 72dpi limits, historical typefaces, literal monochrome styling.

## Teenage Engineering - hardware interfaces

- **Idea.** Tactile, playful industrial design: few controls, one-to-one mapping between a control
  and its result, immediate physical feedback.
- **Verified details.** OP-1 Field: 4 modes, 4 encoders in blue, ochre, grey and orange mapped to
  on-screen parameters, 4 stereo tape tracks, 4 parameter pages, flush colour display; muted
  encoders, colourless keys except Record and Mic, encoders that also push. TX-6: 6 stereo/12 mono
  inputs, 48x64 monochrome display, configurable knobs, 90x62x23mm, 160g, 8h. EP-133 K.O. II: 12
  pressure pads, fader, 4 groups x 99 patterns, a "super segment hybrid display" with fixed
  colourful icons (some abstract: a red umbrella is undo). Pocket Operator: single PCB, no case, 23 buttons, 2 knobs, mono LCD.
- **Screen.** Cap controls per surface; map colour or position one-to-one from control to result;
  immediate press feedback; reserve playful icons and graphics for brand or rare moments, not daily
  task UI.
- **Misuse.** Copying tiny displays, cryptic icons and shared button combinations into enterprise
  UI. A review of TX-6 notes cramped controls, confusing button combinations and inputs too close
  for standard jacks, failing Rams' "understandable" and Kare's recognition test.
- **Not for screens.** PCB, battery, jack and casing engineering, price.

## Adam Wathan and Steve Schoger - Refactoring UI (2018)

- **Idea.** Visual hierarchy, spacing and colour systems make an interface look designed without a
  stylesheet rewrite.
- **Source rules.** Hierarchy through colour and weight, not size alone; 2 to 3 text colours (dark
  not black, grey, lighter grey); 2 font weights (400/500 regular, 600/700 emphasis, avoid under
  400); no grey text on colour; fewer borders, using shadow, contrasting background or spacing;
  offset shadows vertically; never enlarge 16 to 24px icons 3x to 4x, enclose them instead; primary
  action solid and high contrast, secondary outline or lower contrast, tertiary a link; red
  destructive styling only when destruction is the primary act. Start with too much whitespace;
  define shades up front; do not rely on colour alone; design empty states.
- **Screen.** Make spacing, type, colour and icon-size scales tokens; specify empty states; keep
  adjacent spacing steps at least 25 percent apart. (Community notes also cite 4 to 128 spacing
  steps, 45 to 75 character lines and 300 to 500px forms; not verified against the paid PDF.)
- **Misuse.** Treating the 2018 examples as a fixed Tailwind/slate/indigo look; removing borders
  that carried grouping; whitespace in dense tables.
- **Not for screens.** Specific palettes, fonts or component-gallery looks as canon; the book has no
  motion guidance.

## Emil Kowalski - "AI for UI" and motion rules

- **Which artifact.** "AI for UI" is Emil Kowalski's paid self-paced course at aiforui.dev
  (announced 27 Oct 2026, early access Dec 2026), not a talk. His earlier public course is
  animations.dev. The paid lessons are not reproduced here; the rules below are his public UI motion
  guidance from the guides and open skill pages listed under Sources.
- **Idea.** Motion should explain state and causality; remove it where it slows repeated work, and
  keep what remains fast, interruptible and physical.
- **Source rules.** Remove animations for hover or actions seen tens or hundreds of times daily;
  never animate keyboard actions. Durations: micro 100 to 150ms, tooltips and dropdowns 150 to
  250ms, modals and drawers 200 to 300ms; stay under 300ms; exits about 20 percent faster; larger or
  longer travel slower. Easing: enter and exit ease-out, on-screen morph ease-in-out, hover ease,
  constant movement linear; prefer custom curves. Press scale 0.97; enter from 0.9 or more (example
  0.93), never scale(0); transform-origin at the trigger; tooltips 0.125s ease-out transform and
  opacity, first delayed then 0ms; 2px blur (under 20px in the skill) to mask. Animate transform and
  opacity, not margin. Animations must interrupt and retarget from the current state and never block
  clicks; gestures track 1:1, rubber-band, dismiss by velocity and project momentum; 44px minimum
  hit area. (Numeric spring stiffness and damping are in the paid course.) The `animate` skill's
  decision tables own the project's final duration tokens; where its ranges differ from Kowalski's
  (modals and drawers 200 to 500ms), follow `animate`. `better-ui` uses 0.96 rather than Kowalski's
  0.97 press scale; the project's component skill wins.
- **Screen.** Motion tokens by role, about 150ms default, interruptible overlays, reduced-motion
  support.
- **Misuse.** Animating repeated admin work; transitioning all properties; layout animation; long
  springs; generic "AI" motion.
- **Not for screens.** The course sales funnel and agent-workflow framing.

## Contradictions worth keeping

- Teenage Engineering's playful colour and abstract icons conflict with Rams' neutral "unobtrusive"
  and Kare's recognition test. Use play at the brand edge, not on daily task UI.
- Rams and Refactoring UI agree on reduction; Teenage Engineering and press scaling agree on tactile
  feedback, but frequency decides whether it stays.

## Sources (accessed 2026-12-20)

- Rams: https://www.vitsoe.com/us/about/good-design ;
  https://rams-foundation.org/foundation/design-comprehension/theses/ ;
  https://collections.vam.ac.uk/item/O1360553/et66-calculator-et66-calculator-dieter-rams
- Kare: https://computerhistory.org/profile/susan-kare/ ;
  https://www.smithsonianmag.com/innovation/how-susan-kare-designed-user-friendly-icons-for-first-macintosh-180973286/
  ; https://stanford.edu/dept/SUL/sites/mac/primary/interviews/kare/trans.html
- Teenage Engineering: https://teenage.engineering/products/op-1 ;
  https://teenage.engineering/products/tx-6 ; https://teenage.engineering/products/ep-133 ;
  https://teenage.engineering/products/po ;
  https://www.soundonsound.com/reviews/teenage-engineering-op-1-field ;
  https://www.musicradar.com/reviews/teenage-engineering-tx-6-mixer
- Refactoring UI: https://refactoringui.com/ ; https://refactoringui.com/book/table-of-contents/
- Kowalski: https://aiforui.dev/ ; https://aiforui.dev/skills ;
  https://aiforui.dev/skills/interrupt-ui ; https://aiforui.dev/skills/animate ;
  https://aiforui.dev/skills/gestures ; https://aiforui.dev/skills/animation-performance ;
  https://emilkowal.ski/ui/7-practical-animation-tips ;
  https://emilkowal.ski/ui/you-dont-need-animations
