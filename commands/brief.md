---
description: "One-screen runtime brief for mobile: what needs a decision, what is running"
targets:
  opencode:
    agent: lead
    subtask: false
---
Show the Mide runtime brief. Request: $ARGUMENTS

## Steps
1. Run `~/Mide/scripts/mide runtime brief`. If it fails because the runtime is not initialized, say so in one line and stop.
2. Present the output as it is, at most 12 lines. Do not add a long summary.
3. If it lists "Needs you", ask the operator which item to act on, with at most 3 options and a recommended default.
4. Do not paste the full digest. Offer `mide runtime report` only if asked.

## Discipline
- This operator is on mobile. Short, plain, no wide tables, no code dumps.
- The brief is a read. Do not change policy or dismiss anything without the operator's answer.
