---
description: Run the backend test suite (pytest) and report exact results
agent: tester
---

Run the backend test suite:

$ARGUMENTS

Delegate to `@tester` to run `.venv/bin/python -m pytest` from `server/` using `server/settings/test.py`. Report exact PASS/FAIL counts per test file, separating environmental failures from application failures. The tester reports only — no production-code fixes. Do not commit or push.
