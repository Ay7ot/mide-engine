# Interaction and usability canon

Sources fetched 2026-12-20. "Source" rules come from the cited work; "screen" rules are the
adaptation for digital UI. Use with `better-accessibility`, `apple-design`, `animate` and
`design-canon`.

## Don Norman - affordances and signifiers (The Design of Everyday Things, revised 2013)

- **Idea.** An affordance is a possible action; a signifier is the perceivable cue for where and how
  to act. Design signifiers, not invisible affordances. "Human error" is often bad design;
  complexity is fine, confusion is not.
- **Source checks.** Discoverability, feedback, conceptual model, affordances, signifiers, mappings
  and constraints. Feedback is immediate, informative and prioritized; a 0.1s delay is
  disconcerting. Use natural spatial mappings, constraints and a clear conceptual model. Assume
  error: undo, reversibility, sensibility checks and prominent acted-on objects; a confirmation
  dialog is a weak guard against mistakes. Interruptions cost.
- **Screen.** Visible cues on controls; optimistic echo or immediate feedback; undo over
  confirmations; previews; stable mappings; sensible constraints.
- **Misuse.** "Affordance" as a styling word; confirm-everything; forcing functions users learn to
  bypass.
- **Not for screens.** Literal doors, faucets, switches and elevators.

## Steve Krug - Don't Make Me Think (2000; Revisited 2014)

- **Idea.** A screen should be self-evident, or at least self-explanatory. Users scan and satisfice;
  they do not read every word or weigh every option.
- **Source rules.** First law: remove the question marks. Second law: mindless, unambiguous clicks;
  three mindless clicks are equal to one click that requires thought (exceptions: repeated paths,
  slow loads). Third law: "Get rid of half the words on each page, then get rid of half of what's
  left." Design for scanning. Use conventions; clarity trumps consistency; innovate only when
  clearly better. Prominence matches importance; grouping and nesting show structure. Trunk test:
  site ID, page name, sections, local nav, you-are-here marker, search. Touch has no hover or
  cursor; mobile depth is fine with obvious paths and zoom.
- **Screen.** Plain labels, scannable headings, no hover-only actions, run the trunk test on real
  pages.
- **Misuse.** "Don't make me think" as remove all complexity; "half the words" as delete needed
  content; three clicks as a hard cap.
- **Not for screens.** 2014 screenshots, billboard literalism, print layout.

## Apple - Macintosh Human Interface Guidelines (1992; first edition 1987)

- **Idea.** Direct manipulation, consistency and user control: the user's object stays visible and
  effects are immediately visible. A metaphor must be familiar without limiting capability.
- **Source rules.** Direct manipulation; see-and-point (noun-then-verb or drag-object-onto-object)
  to avoid recall; consistency across the product, versions, standards, metaphors and expectations;
  WYSIWYG and progressive disclosure, no screen/print surprise; the user initiates, is warned before
  destruction but may proceed; feedback as immediate as possible, with explanation for delays;
  forgiveness through reversible actions and warnings before irretrievable loss (frequent alerts
  signal bad design); perceived stability (dim unavailable items); aesthetic integrity, no arbitrary
  symbols; modelessness with documented exceptions.
- **Current continuity.** iOS default controls 44x44pt (28x28 minimum), macOS 28x28 default (20x20
  minimum); motion is optional and reduce-motion tightens springs, tracks gestures and fades. WCAG
  2.2: 24x24 CSS px minimum (AA), 44x44 enhanced (AAA).
- **Screen.** Use direct manipulation where the object is visible, show the effect immediately, make
  destructive actions reversible or warned, dim unavailable items instead of hiding them, and keep
  control hit areas at today's minimums (24px WCAG AA, 44px touch) rather than the 1992 pixels.
- **Misuse.** Desktop metaphor or skeuomorphism literalism; consistency as sameness; forgiveness as
  confirm-all; banning all modes; 1992 mouse mechanics.
- **Not for screens.** Fixed-pixel Mac UI, menu bar, scrollbars, Trash and printing metaphors.

## Bret Victor - Inventing on Principle (CUSEC keynote, 20 Jan 2012)

- **Idea.** "Creators need an immediate connection to what they're creating." Feedback delay kills
  idea discovery; a new medium requires rethinking inherited representations. A real principle gives
  a sharp yes/no test, not "make it simple".
- **Source rules.** Change code and see output immediately; scrub parameters directly; reveal
  bidirectional mapping between representation and result; map time to space (pause, rewind, trails,
  future); show data and comparisons (before/after shadows); build live prototypes, not static
  arguments.
- **Screen.** Live preview in authoring and configuration tools; optimistic controls; visual diffs;
  undo timelines; data-first admin views.
- **Misuse.** Creator-tool immediacy applied to checkout, payments, destructive or async actions;
  raw data shown to end users; literal "no delay" over networks.
- **Not for screens.** Live-coding demos, two-handed iPad performance and career advice.

## WWDC 2018 Session 803 - Designing Fluid Interfaces

- **Idea.** Interaction and visuals are inseparable; direct manipulation must respond continuously
  and stay interruptible. Gestures are not self-evident, so they need signifiers and alternatives.
- **Source rules.** Respond on touch-down, confirm on touch-up; drag off cancels and drag back
  re-arms; 1:1 tracking with the relative grab point. Swipe hysteresis is usually 10pt on iOS;
  detect gestures in parallel and cancel the others; avoid end-only recognizers; a double-tap can
  delay taps about 0.5s. Stay redirectable and interruptible; detect pauses by acceleration, not
  timers. Spatial consistency with symmetric enter and exit; hint in the gesture direction; amplify
  short inputs with momentum; rubber-band soft boundaries. Smoothness depends on content change, not
  framerate alone; behaviour is not a fixed animation. Springs use damping ratio and frequency
  response, not a duration: 100 percent damping has no overshoot, 0 percent oscillates indefinitely;
  start at 100 percent, 80 percent for a momentum dismiss. Project endpoints from velocity plus
  deceleration rate (position, scale, rotation). Teach gestures with clipped content, paging dots,
  grabbers, elevation and paired animation; build interactive demos.
- **Screen.** Native scroll; Pointer Events and `touch-action`; spring libraries; reduced motion;
  never make a gesture, hover or end-only recognizer the only path.
- **Misuse.** Gesture-only navigation, scroll hijacking, bounce on every transition, copying iPhone
  constants into web.
- **Not for screens.** The iPhone X home gesture, pressure, picture-in-picture and TV focus engine.

## Contradictions worth keeping

- Norman, Apple, Victor and WWDC agree on visible cues, feedback, direct manipulation and
  reversibility. They disagree on when convention may be broken: Krug says clarity trumps
  consistency; Apple treats consistency as primary and warns before breaking it.
- Victor demands immediacy; payments and async actions need confirmation, progress and idempotency
  instead.
- bounciness is purposeful in WWDC drag/dismiss gestures, but original HIG wants animation used
  sparingly and current HIG makes motion optional.

## Sources (accessed 2026-12-20)

- Norman: https://jnd.org/affordances-and-design/ ; https://jnd.org/signifiers-not-affordances/ ;
  https://archive.org/details/thedesignofeverydaythingsbydonnorman
- Krug: https://archive.org/details/SteveKrugDontMakeMeThink ;
  https://sensible.com/dont-make-me-think/
- Apple HIG:
  https://archive.org/stream/inside-macintosh-1992-1994/1992-human_interface_guidelines_djvu.txt ;
  https://developer.apple.com/design/human-interface-guidelines/
- Victor: https://worrydream.com/InventingOnPrinciple/ ; https://vimeo.com/36579366
- WWDC 2018: https://developer.apple.com/videos/play/wwdc2018/803/ ;
  https://nonstrict.eu/wwdcindex/wwdc2018/803
- Timing and target size: https://www.nngroup.com/articles/response-times-3-important-limits/ ;
  https://www.w3.org/WAI/WCAG22/Understanding/target-size-minimum.html
