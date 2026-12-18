# Review brief (ephemeral)

Use for a batch of changes or a pull request where the reviewer is new to the
area or lacks the session context. Publish it on the pull request with the
`pr-artifacts` skill (pin `--commit <full head OID>`), or keep it in the project
workspace outside the tracked change and link it from the review packet. Retire
it after the batch merges or is abandoned.

## Template

```markdown
# Review brief: <title>

- Head SHA: <full 40- or 64-character OID> (valid only for this head)
- Ephemeral: retire after merge
- Author: <name or agent role> (optional)

## Why this change
One short paragraph on the problem and intended outcome.

## What changed
The few components, routes, files or data paths that matter. One sentence per
group; paths for the details.

## Reading order
1. <path or directory>: what to look for
2. <path or directory>: what to look for
3. ...

## Risk map
| Area | Risk or failure scenario | Evidence |
|---|---|---|
| ... | ... | test, screenshot, diagram or note |

## Before and after
Attach screenshots, video or an interactive view when the change affects what a
person sees. Name each attachment.

## Verification
- Commands run and result summary
- Raw output stays in the review packet or CI; this brief is not evidence
- `TESTING.md` test map or artifact reference, when present

## Open questions for the reviewer
- <decision or risk that needs a human judgement>
```

## Rules
- One brief per batch or pull request; do not mix unrelated changes.
- Pin the head commit. If the head moves, update the brief or retire it; an
  old brief does not describe the new head.
- Link evidence; do not paste secrets, PII, local paths or unredacted logs.
- Keep it explanatory, not a duplicate diff. The reviewer still reads the code
  for the riskiest areas.
- Ephemeral by design: mark it retired after merge or abandonment, or delete it
  with approval where the project allows.
