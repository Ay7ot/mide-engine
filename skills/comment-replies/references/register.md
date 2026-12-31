# Register

Two replies can both be correct and still one of them reads wrong, because it
does not sound like the person it answers. Register is the shape of the
message: how long it is, how it starts, whether it is paragraphs or a run-on,
how much structure it uses, how directly it asks. Match that shape, keep your
own spelling and punctuation.

## Read the person first
Look at the last two or three messages from the person you are answering, in
this thread and in the same channel. All examples in this file are synthetic,
written to show shape. Real people are never named here.

| Axis | What to notice | What to do |
|---|---|---|
| Length | One line, a few sentences, long paragraphs | Aim inside their usual band, not longer |
| Sentences | Lowercase run-ons, or full sentences with stops | Match the rhythm; do not fake typos or slang |
| Structure | One flowing paragraph, or two paragraphs, or lists | Use the same shape; no headings unless the thread uses them |
| Directness | Asks straight out, or builds context first | Answer as directly as they ask |
| Opening | Greeting, first name, or straight in | Same, or none |
| Emoji | None, or used freely | Off by default; at most sparingly, only if the thread uses them |
| Channel | Chat, ticket comment, review thread | Short and plain in chat; specifics where the thread is technical |

Do not mirror: spelling mistakes, slang you do not use, emoji habits, or a
level of casualness you cannot keep up. Normally you copy the shape and stay
yourself.

## Three shapes you will meet
Synthetic examples, not real messages.

### Voice-note style
Short run-on, lowercase, context first, asks in the middle of it, tells you
why they care.
> "does the export include archived rows too or only the active ones? asking
> because I'm putting the handover doc together today"

Reply: answer the question in the first sentence, then the one fact that
answers the why. Plain sentences, no headings, one or two lines.
> "Only active ones. Archived rows are a separate file, so you can say that in
> the handover doc."

### Two-paragraph explainer
Full sentences, proper punctuation, no greeting. First paragraph: what is
happening and why. Second: what they would do.
> "It looks like the import is still running when the export starts, so the
> file gets yesterday's rows.
>
> For now I'd hide the export button during an import and turn it back on when
> the job finishes."

Reply: same order. What you found, then what you recommend. One or two short
paragraphs at most. Do not add a heading or bullets to it.

### Careful asker
Greeting with a name, thanks, context, then exact questions, one per
paragraph, complete sentences.
> "Hey [name], I'm setting up my local environment. Could you point me to the
> test accounts and the setup steps? Also, should the older tickets go on the
> current board or a separate one?"

Reply: exact answers to each question, in the order asked, same level of
detail. No greeting needed if it is a fast thread; use one if they started
with one and the thread is new.

## What good looks like
- Reply in the channel they wrote in, not in a channel you prefer.
- If they wrote two lines, do not send five.
- If they used no headings, use none. Plain paragraphs even for a long reply.
- If they asked two questions, answer both, in order, and nothing else.
- If they shared a reason, answer the reason, not only the question.

## Person notes
The operator keeps one note per person in the private data directory:
`knowledge/people/<first-name>.md`. A note holds role, project, channel,
how they write (observed, with the date and where it came from), how they
prefer decisions, and anything relevant to talking to them.

- When the operator mentions someone new, or sends a screenshot of someone,
  create or update that note the same turn. Do not wait to be asked.
- If you cannot write to the operator's private data (a read-only agent),
  say in your reply that a person note is needed so the lead or operator adds
  it.
- Add observations as facts with a date and source. Keep inference labelled.
- No passwords, contact details, health details or anything you would not put
  in a private work notebook.
- Link the person from the `Owner / stakeholders` line in the project's
  `context.md`.
- Never put a person note or a real name in the public engine repo. Public
  examples are synthetic and use placeholders like `[name]`.
