# Pages, section order and voice

The source is a personal portfolio for a product designer who also builds.
Structure follows the visitor's questions in order: who are you, what have you
made, can you do mine, how do you work, have others trusted you, what does it
cost to ask, how do I start. Keep that order or cut sections, not reorder them
into a sales funnel.

## Page map

| Page | Job | Key modules |
|---|---|---|
| Home | Prove design and engineering ability in one scroll | hero with feed, selected work carousel, why-me card, playground, services, process, tools, built list, testimonials, FAQ, contact |
| About | Show the person behind the work | intro with portrait and facts, off-the-canvas gallery, favourites list, sticky-note wall, closing CTA |
| Case study | Show one project end to end | progress bar, hero, facts, brief, goals, system, sections, next, footer |
| Résumé | Quick download | PDF opened or downloaded from a labelled button; no dead link |
| Utility | Sharing and feedback | share sheet, lightbox, toast, copy email |

A one-page site is fine. If the About page has real personality content, give
it its own route rather than crowding the home page.

## Home section order

The table labels are functional descriptions of the source order, not copy to
reuse. Write your own eyebrows, headings and pitches.

| # | Section role | Heading pattern | Module | Right-hand pitch + CTA |
|---|---|---|---|---|
| 1 | Hero (no eyebrow; optional seasonal greeting) | 3-line display: role, mindset, approach | hero copy, two buttons, client logo wall | right column: two opposite-scrolling feed columns of work shots |
| 2 | Work | 2-word work heading | carousel with dot timer and arrows | short pitch plus a contact CTA |
| 3 | Why me | one-statement card with a résumé button | phone mockup plus 4 to 6 rotated stickers | (inside the card) |
| 4 | Explorations | playground heading | filter dock plus mosaic of exploration shots, lightbox | collection sentence, project CTA |
| 5 | Services | service heading | numbered accordion with descriptions and tag clouds | who you help, booking CTA |
| 6 | Process | process heading | process card (reading or timeline) | how you keep the client in the loop |
| 7 | Tools | one-line statement about the toolkit | orbit or grid of tool tiles inside a card | none |
| 8 | Built | list heading | numbered list of shipped plugins, prototypes, sites with year and type | why building matters |
| 9 | Testimonials | quotes heading | chat inbox, comment pins or quote cards | how the quotes were collected |
| 10 | FAQ | questions heading | accordion, first open | short line with a text link for questions |
| 11 | Contact | two-sentence invitation with the first phrase dimmed | primary and ghost buttons, copy email and social links, live status line | one physical toy (badge, sketch canvas) |
| 12 | Footer | signature or bar | signature drawing, CTA pair, copyright, links | |

Sections 1 to 4 carry the portfolio proof. Do not ship fewer than work,
process or services, and contact. Drop tools, built or testimonials first if
the content is thin; an empty shell reads worse than fewer sections.

Section rhythm: every section after the hero uses the same split head (eyebrow
and 28px title left, 16px pitch and CTA right), hairline rules only where they
group rows, and generous air. Use 360px desktop top padding and 200px at 900px
and below in the stylesheet (the live site's divider class renders 240px). The
eyebrow dot rotates through blue, red, lime and magenta; assign one colour per
section and keep it stable.

## About page

1. Breadcrumb, eyebrow "About me", h1 in the display voice, one short bio
   paragraph, then a three-row facts list (experience, what you are looking
   for, where you are based) with small icons.
2. Primary and ghost buttons (résumé, profile), beside a tall rounded portrait
   with a pill caption.
3. Outside the work: eyebrow and heading, a 4-photo gallery with captions,
   two paragraphs of personality, and a favourites list of 6 icon and
   label pairs. Keep captions specific and funny; no stock-photo energy.
4. "The wall": a sticky-note guestbook (optional, needs a backend and
   moderation). If you cannot moderate it, replace it with a static note
   board or omit it.
5. Closing CTA: one line plus primary and ghost buttons.

## Case-study outline

1. Fixed 3px progress bar in blue.
2. Breadcrumb, kicker, title, one-paragraph lead, cover media.
3. Facts strip: role, team or scope, timeline, tools (3 columns).
4. Brief: what was wrong, for whom, why it mattered.
5. Goals: 3 cards with a blue number, title and one outcome sentence.
6. The work: 3 to 6 sections, each with a kicker (blue step number), heading,
   short paragraphs and full-width rounded media. Use captions.
7. System or decisions: colour swatches, type, components, loop pills of the
   working method, point chips of what changed.
8. Outcome and next case. Be honest about results; no invented metrics.

The examples below are original, illustrative wording in the same voice. Do
not reuse sentences, headings, stickers or microcopy from the reference site.

- First person, plain, specific, quietly confident. Short sentences. Address
  the visitor as "you".
- Lead with what you do and what the visitor gets. Illustrative: "I design and
  build digital products for small teams, from the first sketch to the shipped
  interface."
- Eyebrows are short nouns or questions. Illustrative: Work, Why me,
  Explorations, Services, Process, Tools, Built, Testimonials, FAQ, Contact.
- Headings are 2 to 5 concrete words in title case. Illustrative: Selected
  work, Visual playground, What I do, How we work, Things I ship, Client
  notes, Common questions.
- One idea per section. The right-hand pitch is one or two sentences that
  answer "why this section matters to me", not a feature list.
- Buttons are verbs. Illustrative: See work, Book a call, Start a project,
  Say hello, Download CV, Email me, Copy email. The arrow direction carries
  meaning: down for a jump on the page, -45deg for an external link.
- Stickers are first-person, sentence case, 4 to 6 words. Illustrative: "Open
  for new work", "Built and tested", "Let's make it". At most one per claim.
- Microcopy is human and low-pressure. Illustrative: "Replies within one
  business day", "Click to skip", "Drag the board", "Still have a question?
  Send a note." Never use "Oops!", "Something went wrong", or a fake urgency
  line.
- Proof beats adjectives. Show logos (with permission), a process, shipped
  things, comments with name, role and company, and a FAQ that answers scope,
  time, remote work, building and hiring. No "passionate about crafting
  delightful experiences".
- Dates, counts, years and availability must be true. If a number is not
  known, leave it out.
- Use "·" between short meta items and a colon to introduce a list. Avoid
  exclamation marks except inside a sticker, and at most one emoji on the
  whole page.

## Section variants

The source ships alternative layouts per section and lets the owner pick one:
process as reading, timeline, tabs or accordion; testimonials as chat inbox,
comment pins, quote-card grid or swipe deck; tools as orbit, floating field,
flow or grid; services as accordion or list; contact as the two-column card or
a centred simple CTA. Choose one variant per section and keep it consistent.
Do not expose a variant picker to visitors and do not mix two variants of the
same section on one page.

## Seasonal skins

The source adds a date-driven seasonal layer: snow dots, a greeting in place
of the hero eyebrow, a hat on the brand mark, confetti or a gift, a small
music bar bottom right, and seasonal copy. Treat it as a skin over the base
language:

- the base design must be complete and correct without it;
- skin elements are decorative (`aria-hidden`), never gate content, controls
  or form submission;
- no autoplaying audio; the music bar needs a visible play control, remembers
  a pause and starts collapsed;
- respect reduced motion (no snow, no confetti) and hide on case studies;
- remove it after the season and keep its DOM out of the core layout.

## What not to copy, and anti-patterns

- Do not reuse the source's text, name, photo, likeness, logos, icons, videos,
  client names, testimonials, résumé or contact details.
- Do not ship the intro loader as a gate; it is optional and skippable.
- Do not add a second accent colour. Electric blue is the only signal; the
  four dot colours and six sticker colours are decoration.
- Do not turn the whole page into cards, or add drop shadows and gradients to
  surfaces. The canvas is flat and quiet.
- Do not put stickers, snow, cursor tags and a music bar on the same page as a
  loader and a wall; one toy, at most two ambient details.
- Do not copy the source's low-contrast greys and blue buttons as-is; use the
  fix tokens in `tokens.md`.
- Do not build a portfolio without real work. If there is no real case study
  yet, show one honest project or a "work in progress" note instead of filler.

## Evidence

Observed on 2026-12-27: home and about pages, one case-study shell, sitemap
(four case studies), the 236 KB shared stylesheet, computed styles at 1440x1000
and 390x844 in light and dark, and a headless Chromium pass. The case-study
body is client-rendered; its CSS blocks were read, not its rendered content.
Client testimonials and logos belong to their owners and were not recorded.
