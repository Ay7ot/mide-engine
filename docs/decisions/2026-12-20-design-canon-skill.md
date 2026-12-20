# Design canon skill for base designs

- Status: Accepted
- Date: 2026-12-20
- Deciders: Mide lead
- Source: Bridger Tower, X, 18 Dec 2026,
  https://x.com/bridgerto/status/2133978481692479805, listing 24 design
  references. Six cluster research notes are persisted in Mide memory (project
  `mide`, fetched 2026-12-20); primary source URLs are cited in each reference.

## Context

The operator shared 24 design sources: Müller-Brockmann's Swiss grids,
Bringhurst's typography, Dondis' visual literacy, Albers and Sanzo Wada on
colour, Rams' Braun work, Paul Rand, the IBM design guide, Vignelli's subway
map, the SBB CFF FFS design system, Kenya Hara, Tufte, Susan Kare, Norman,
Krug, Apple's original HIG, Bret Victor, WWDC 2018 Fluid Interfaces, Refactoring
UI, Teenage Engineering, Bloomberg Terminal, Linear, Stripe and Emil Kowalski's
AI for UI.

Mide had operational design skills (layout, typography, colour, detail,
accessibility, motion, dashboards, design systems) but no shared foundation:
builders chose defaults from whichever narrow skill they loaded, with no cited
rule behind the choice.

## Decision

1. Add `design-canon`: a base design pass in seven ordered steps (grid and
   rhythm, type, colour, information, interaction, craft, usability), the
   non-negotiables, traps, review format and checklist. Each step points at its
   reference and the companion skill that owns the detail; companions own their
   tokens and win on conflict.
2. Add six references under `skills/design-canon/references/`:
   `grid-and-layout.md`, `typography-and-literacy.md`, `color-interaction.md`,
   `information-design.md`, `interaction-and-usability.md`,
   `craft-and-material.md`. Every one of the 24 source rows carries the idea,
   source rules with numbers and URLs, the screen adaptation, misuse, what is
   not useful for screens, and the contradictions worth keeping.
3. Wire it into the base design path: builder, lead and reviewer load it
   (REQUIRED_SKILLS updated); 19 design skills cross-reference it;
   `/init-project` records base design defaults under the new Base design field
   in the project context template; `docs/skills.md` lists the row and the
   provenance note.
4. Keep `metadata.audience` and no `upstream`: the skill is an original
   synthesis, not an adapted source; references quote briefly, paraphrase and cite.

## System design component check

Trigger: none. No runtime component, dependency, cache, queue, background job,
data store, public API or cross-service call is added. The change is design
guidance, agent procedure, template and documentation. System design pass: n/a.

## Alternatives

- **Fold the canon into each existing design skill.** Rejected: the foundations
  are shared; copying them into 19 skills would drift and flood them.
- **One skill per cluster (six skills).** Rejected: the clusters overlap and
  six triggers would compete with skills that already own layout, type, colour.
- **Copy source excerpts or images.** Rejected: copyright and staleness; short
  attributed quotations and paraphrase are enough.

## Risks

- Source contradictions (Tufte vs Bloomberg density, Vignelli's map failure,
  Hara's emptiness vs contrast, Teenage Engineering vs Rams) could confuse an
  agent; each reference records the conflict and how to choose by task.
- Numbers can become dogma (66ch, golden ratio, 1.20 leading); the canon marks
  them as defaults and lists the traps.
- Source numbers conflict with companion skills; the canon defers final tokens
  to the owning skill (`animate`, `better-typography`, `better-ui`) and notes
  the difference.
- Source facts can drift; references state edition and fetch date.
- A broad trigger could load the canon for every UI task; the description limits
  it to base designs, defaults and foundational decisions.
