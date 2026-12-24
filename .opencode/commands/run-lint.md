---
description: Run lint checks (ruff for backend, oxlint for frontend) and report results
agent: tester
---

Run lint checks:

$ARGUMENTS

Delegate to `@tester` to run:
- Backend: `ruff check apps server tests manage.py` from `server/`
- Frontend: `cd client && npx oxlint src --max-warnings 0`

Report exact PASS/FAIL results, separating pre-existing warnings from new issues introduced by the current change. The tester reports only — no production-code fixes. Do not commit or push.
