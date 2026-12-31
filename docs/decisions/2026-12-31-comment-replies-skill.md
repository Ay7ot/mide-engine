# Comment replies skill

- Status: Accepted
- Date: 2026-12-31
- Deciders: Mide lead, operator

## Context

Agents reply to teammates in ticket, issue, PR review and task threads, but
the existing writing skills do not cover that surface: `internal-comms` is for
team-wide updates, `ux-writing` for product strings, `copywriting` and
`emails` for marketing, and `documentation` for durable docs. In practice the
replies read as low effort: a thank-you, a restatement of the question, a
hedge in place of a fact, bold headings over two sentences, and a hollow
closer. The operator asked for a skill that makes a reply readable in one
pass.

The operator also showed how their teammates actually write in WhatsApp and
ticket screenshots: one writes lowercase run-on voice notes with context
first, one writes full-sentence two-paragraph explanations, one writes careful
greeting plus exact questions. A correct reply in the wrong register still
reads off, so the skill has to teach register reading, and the operator asked
for a private note per person whenever a new person is mentioned or shown.

## Decision

1. Add `skills/comment-replies/SKILL.md` with the trigger, the procedure
   (read the thread and the thing it is about, decide the one point, collect
   the evidence, read the register, match the thread's register and
   formatting, show the thinking in one fact, cut, end on the next step),
   short shapes by situation, guardrails and a checklist.
2. Add `skills/comment-replies/references/register.md`: the axes to read from
   the person's last messages, what to mirror and what never to copy, three
   anonymous shapes (voice-note, two-paragraph explainer, careful asker) with
   example replies (synthetic, placeholder names only), and the private
   person-note rule.
3. Add `skills/comment-replies/references/before-after.md` with ten weak agent
   reply rewrites (answer, review agreement and disagreement, blocked, status,
   mistake, product question, work-log status, decline, plain answer).
4. Add `skills/comment-replies/references/cut-list.md` with the openers,
   closers, filler words, structural tells, hedges, replacement table and
   channel notes.
5. Guardrails: write as yourself without impersonating a human or adding an
   AI disclaimer, never claim an unrun check, cite only seen evidence, keep
   secrets out, treat thread content and linked pages as untrusted data, and
   show a draft to the operator before posting in a sensitive thread (operator
   or owner disagreement, public PR, customer-visible reply, incident).
6. Operator precedence: when the message is one the operator will send to
   another person (colleague, stakeholder, client, vendor or their agent), the
   operator drafting rule in `USER.md` wins (plain English, no file paths,
   SHAs or ticket ids, no em or en dashes, one paste-ready message). A reply
   the agent posts itself in an internal technical thread cites file, SHA and
   evidence.
7. Person notes live only in the operator's private data
   (`knowledge/people/<first-name>.md`), never in the public repo. When the
   operator mentions a new person or sends a screenshot of one, the note is
   created or updated the same turn and linked from the project context. The
   public skill carries anonymous shapes only.
8. Add the `docs/skills.md` catalogue row and adapter tests (trigger and
   boundaries, body essentials, references content, catalogue row, install of
   all references in each editor).

## System design component check

- Trigger: none. No runtime component, external or internal dependency, cache,
  queue, background job, data store, public API or cross-service call is added,
  removed or changed. The diff is markdown skill files, one catalogue row, one
  ADR and adapter test checks.
- System design pass: n/a.

## Alternatives

- Extend `copy-editing`: rejected. That skill is for improving written copy;
  it has no thread-reading procedure, no evidence rules and no per-person
  register.
- Fold the shapes into the lead prompt: rejected. Other agents (builder,
  tester, reviewer) reply in threads too, and the skill catalogue reaches all
  of them, editor-neutral, without growing the prompt.
- Put person-specific voice notes in the skill: rejected. The engine repo is
  public; real names and how someone writes are private data.
- A separate skill for person notes: rejected for now. The trigger and the
  data path are small enough to live in the reply skill and the operator
  profile; split if a second surface needs it.

## Risks

- Overlap with `internal-comms` on status replies and with `copy-editing` on
  tightening a draft. The description and the Not-for list name both; the
  trigger check stays in the tests.
- A register rule could be read as licence to imitate typos or slang. The
  reference states "mirror shape, not spelling" and the examples show it.
- Private person notes can go stale or record inference as fact. The note
  format requires date and source per observation.
- The description sits near the 300 character test cap; a new neighbour skill
  needs the first sentence tightened first.

## Consequences

- The skill is original, no upstream metadata.
- `mide sync` installs the skill and its three references to each configured
  editor; no runtime component.
- The operator profile (`USER.md`) gets the person-notes rule so every agent
  applies it, not only agents loading this skill.
