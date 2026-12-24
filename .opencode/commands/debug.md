---
description: Root-cause analysis of a bug, regression, or failing test (evidence only, no fix applied)
agent: orchestrator
---

Debug the following:

$ARGUMENTS

Delegate to `@debugger` for hypothesis-driven root-cause analysis against the
actual failing environment, including recent-change (`git log`/`blame`) surface.
Return the confirmed cause with evidence, plus a minimal fix spec and regression
test — do not apply a fix.
