# Motion: mercyasuquo.com design language

Motion here is calm first, then one confident showpiece. The page reveals
quietly, responds tightly to the pointer, and spends its animation budget on a
single physical toy and a few continuous ambient details. Everything is
transform and opacity by default.

## Tokens

| Token | Value | Use |
|---|---|---|
| Standard `--ease` | `cubic-bezier(.22, 1, .36, 1)` | almost everything: reveals, hovers, accordions, nav |
| Pop `--pop` | `cubic-bezier(.34, 1.56, .64, 1)` | stickers, pills, dots, burger lines, small badges |
| Toggle spring | `cubic-bezier(.34, 1.4, .64, 1)` | sun and moon swap, 0.7s |
| Wipe | `cubic-bezier(.65, 0, .35, 1)` | list row clip-path reveal |
| Durations | 0.25s micro, 0.45s standard UI, 0.9s reveal, 1.2s media settle | keep within these |
| Linear | only timers, progress and marquees | never for UI state |

`prefers-reduced-motion: reduce` disables every animation and transition,
sets `scroll-behavior: auto`, removes marquees and drift, stops autoplay, and
shows the final state immediately. The page must read complete with JavaScript
off as well.

## Scroll reveal

Base reveal: start `opacity: 0; translateY(22px)`, end at rest; 0.9s standard
ease; delay through a `--rd` custom property. Trigger once at about 15 to 20%
visibility. Below-the-fold sections share one system, for example a root class
plus a per-section `in` state, with item stagger as `--sd` and a delay of 70 to
140ms per item capped at nine.

Signature entrances (the source gives each module its own vocabulary; use one
per module, not all at once):

| Module | Entrance |
|---|---|
| Work carousel | opacity 0, scale .9, blur 10px to 1 over 0.9 to 1.2s |
| Playground cards | translateY(40px), scale .92, 70ms stagger, 0.6 to 0.9s |
| Services rows | translateX(-48px) to 0, 90ms stagger, 0.6 to 0.8s |
| Built list rows | `clip-path: inset(0 100% 0 0)` to `inset(0)`, 0.9s wipe, 140ms stagger |
| FAQ rows | `rotateX(-75deg)` from the top edge to 0, 90ms stagger, 0.5 to 0.8s |
| About portrait | circular clip 0% to 80% at 50% 45%, 1.2s |
| Process pills, tool tiles | scale .4 or 0 to 1 with pop easing, 110ms stagger |
| Testimonial list and thread | slide in from opposite sides, 0.12s offset |

Note: a `rotateX` or `clip-path` entrance needs `transform-origin` set and
must not clip content when reduced motion is on.

## Micro-interactions

- **Primary button:** arrow exits and re-enters on hover (80ms offset);
  decorative radial highlight 120 by 60px at white 35% follows the cursor;
  active scales to .96; background shifts to `--blue-ink-hover`.
- **Ghost button:** background mixes 7% ink into the ghost grey.
- **Nav:** height 104 to 72px in 0.5s with a blurred 70% background and bottom
  hairline fading in. Link hover moves from ink-2 to ink; the active 4px dot
  scales in over 0.3s.
- **Theme toggle:** 0.7s spring rotate and scale swap, hover halo 0.45s, sun
  rotates 45deg on hover.
- **Cards and media:** feed card image scale 1.04 over 0.8s (hover on the
  card); playground image 1.04 over 1s; case shot 1.015 over 1.2s; pin hover
  lifts 3px and scales 1.06.
- **Rows and titles:** service or list title shifts 6px; list arrow circle
  turns blue and rotates its arrow from -45deg to 0; link underline offset 3px.
- **Accordions:** `grid-template-rows: 0fr` to `1fr` over 0.5 to 0.55s; the
  plus rotates 180deg and becomes a minus; body fades in 0.1s after opening,
  tags stagger 50ms.
- **Carousel:** drag to scrub, snap on release; timer dot stretches to 59px
  over 0.6s and fills over 6s linear, paused on hover, focus and off-screen;
  arrows are 38 to 44px circles.
- **Copy and like:** small pop and a temporary label swap ("Copied"), toast
  bottom centre for 3 to 5s.

## Scroll-linked

- **Ruler rails:** 20px fixed columns at both edges from 1240px up, `--bg`
  fill, 1px hatch border, tick lines every 10 and 100px, rotated 9px labels.
  Ticks translate with scroll; a small ink pill at mid-height shows the current
  position. Hide the rails under 1240px so they never cover content.
- **Section rulers:** a 12px tick strip at section boundaries with 100px steps
  and small dark frame labels at the content edges (180 and 1260 at 1440).
  Decorative only, `aria-hidden`, no pointer events.
- **Process:** the timeline variant fills a 2px blue line with progress as the
  section scrolls; the reading variant reveals words through a clip-path and
  brightens the current inline pill. Both stop at 100%, never invert.
- **Case study:** 3px blue reading-progress bar at the top, scaled by scroll;
  hide it under reduced motion.
- **Nav shrink:** once past the hero top, not on every scroll frame.

Use `IntersectionObserver` and passive scroll listeners; update transforms via
`requestAnimationFrame` and avoid layout reads in the scroll handler.

## Continuous ambient

Keep at most two of these running on a page:

- Feed columns scroll up over 46s and down over 52s, linear, with an edge mask;
  pause on hover and focus.
- Stickers drift 6s ease-in-out infinite with per-item delays.
- Active pins pulse a ring at 2.4s; the live status dot breathes; an equaliser
  animates 3 to 4 bars; seasonal snow or confetti falls behind content.
- Gallery tricks: marquee ticker, animated counter, clock. Use only if the
  content earns it.

Continuous motion stops when off-screen, in background tabs, on hover where it
competes with a control, and under reduced motion.

## Physical toys

Pick one per page (contact badge, sticky-note wall, carousel drag, card deck,
signature pen, intro loader). Each one needs:

- pointer capture, a grab cursor, sensible bounds or inertia, and a release
  that settles (no endless wobble);
- a keyboard or button alternative for every action the drag performs;
- a static poster or final state under reduced motion and on touch where the
  interaction cannot work;
- no interference with page scroll (lock only while dragging, restore after);
- a restart or reset (recenter, reshuffle, replay) when the state is lost.

The badge toy in the source hangs from a strap and swings from the drag point
with damping; the wall pans and zooms with buttons; the testimonial deck flings
the top card off-screen over 0.26s and brings the next one forward.

## Intro loader

Only on the home page, once per session. Sequence: tiles spiral in over about
1.2s, the counter climbs to 100 with tabular numerals, the name statement swaps
in (0.6s fade, 1s rise), then the whole layer fades 0.5s and the content is
revealed. Any click or key skips; a short skip hint appears at the bottom
centre after 1.2s.
Never wait on network requests, never exceed about 2.5s, never block reading
after it, and remove it entirely under reduced motion or on repeat visits.

## Performance rules

- Animate transform and opacity; avoid animating box-shadow, filter and
  layout properties on many elements at once.
- `will-change` only on elements currently animating; remove it afterwards.
- Use CSS animations for loops, Web Animations or transforms for physics, and
  one shared `requestAnimationFrame` loop for scroll-linked effects.
- Pause animations when off-screen with `IntersectionObserver`, and stop
  timers in `visibilitychange`.
- No layout shift: reserve image and video dimensions before load, and do not
  mount the loader with a different page height.
- Keep 60fps on a mid-range phone: fewer than about 20 simultaneous animated
  tiles, no blur on large moving layers.

## Do not

- Do not animate every section with a different trick; the vocabulary should
  repeat.
- Do not use linear easing for menus, sheets or buttons.
- Do not spin, bounce or pulse indefinitely near reading text.
- Do not use scroll-hijacking libraries or pin entire pages; sticky sections
  are fine when they release cleanly.
- Do not hide content until JavaScript reveals it without a no-script or
  reduced-motion fallback.
