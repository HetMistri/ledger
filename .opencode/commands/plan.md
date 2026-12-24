---
description: Start an architecture planning workflow (discovery → RFC → approval gate, no implementation)
agent: orchestrator
---

Plan the following engineering task:

$ARGUMENTS

Follow the gated workflow: classify the task, delegate `@scout` discovery first,
then `@architect` (and `@designer` if UI is involved) to produce a specification
with file ownership, acceptance criteria, and a verification plan. Stop at the
APPROVAL GATE — do not implement anything.
