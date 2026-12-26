# Backend E2E Tests

Run:
  cd backend && pytest tests/e2e -q

Frontend E2E requires Playwright (`npm i -D @playwright/test` then `npx playwright install`), currently not installed in this environment. Smoke spec provided at frontend/e2e/smoke.spec.ts.
