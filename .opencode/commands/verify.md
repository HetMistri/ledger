---
description: Full verification run (tests, lint, typecheck, migration check) via tester
agent: orchestrator
---

Verify the current state:

$ARGUMENTS

Delegate to `@tester` to run the full backend/frontend verification suite and
report exact PASS/FAIL results, separating environmental failures from
application failures. The tester reports only — no production-code fixes.
