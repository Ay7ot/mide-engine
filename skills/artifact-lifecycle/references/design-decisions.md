# Design-decisions artifact (ephemeral)

Use before building when a feature still has many open design choices. Put
every choice on one page so the human can decide once, with context.

## Template

```markdown
# Design decisions: <feature>

- Purpose: <what this feature must achieve>
- State: proposal, no implementation yet
- Decision owner: <human or role>

| # | Decision | Description | Diagram or example | Recommendation | Evidence | Human pick |
|---|---|---|---|---|---|---|
| 1 | <choice> | <what the options mean> | <diagram, link or example> | <recommended option> | <source or result> | <blank> |
| 2 | <choice> | ... | ... | ... | ... | <blank> |

## Constraints
- <budget, deadline, compatibility, security or environment limits>

## Next step
The human fills the `Human pick` column. Implementation starts only after the
required approval gate.
```

## Rules
- One row per open decision. Do not hide a decision inside the implementation.
- Include a diagram or example for each choice where feasible; use `diagrams`
  for Mermaid, or link a prototype image.
- Give a recommendation and the evidence behind it, but leave `Human pick`
  blank. A recommendation is not approval.
- Stop for the human approval gate on architecture, major product behaviour,
  security-sensitive, irreversible or costly choices.
- After decisions are made:
  - record lasting choices as ADRs (`record_decision` or `docs/decisions/`),
  - if the format worked, save it as a skill or template before discarding,
  - retire the ephemeral artifact once the decisions are reflected in the plan
    or ADRs.
