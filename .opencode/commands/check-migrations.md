---
description: Check that Django migrations are up to date (makemigrations --check)
agent: tester
---

Run the Django migration check:

$ARGUMENTS

Delegate to `@tester` to run `makemigrations --check --dry-run` from `server/` using `server/settings/dev.py`. Report whether migrations are clean or whether unapplied model changes were detected. The tester reports only — no production-code fixes, no `migrate` without `--plan`. Do not commit or push.
