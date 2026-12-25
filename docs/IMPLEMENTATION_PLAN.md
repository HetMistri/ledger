# Implementation Plan

## Overview

Phase completion: Phase 1 COMPLETE (100%), Phase 2 DONE (100%), Phase 3 IMPLEMENTED (100%), Phase 4 DONE (100%), Phase 5 DONE (100%), Phase 6 PARTIAL (~67%; 4 of 9 API endpoints live and 5 returning `501 service_not_available`), Phases 7–9 DONE (100%). Phases 1–5 and 7–9 are complete; Phase 6 is partial and the full demo run is pending. Phases are sequential due to data dependencies: ingestion before extraction; rule graph before engine; engine before reconciliation and exceptions; API integration last. C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last. All paths in this document are repository-root-relative. There is no `app/rule_graph/` directory; the rule graph lives in `backend/app/rules/` (models, schemas, service).

## Phase Plan

| Phase | Scope | Owner person(s) | Files | Dependencies | Verification |
| --- | --- | --- | --- | --- | --- |
| Phase 1 — Foundation & Schema | Project scaffolding: pyproject.toml, app/config/settings.py, initial Alembic schema; A1 handoff: SQLAlchemy Base/models for RawDocument and Statement, alembic.ini, initial migration; sync Base/Session fix | Person D (with A1 handoff models) | `backend/pyproject.toml`, `backend/app/config/settings.py`, `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial_schema.py`, `backend/app/db/base.py`, `backend/app/db/models.py`, `backend/app/db/session.py` | — | DONE — offline `alembic upgrade head --sql` passes; sync `DeclarativeBase`/Session fix in place; online PostgreSQL upgrade pending |
| Phase 2 — Ingestion | accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata; statement schema and synthetic fixtures | Person A | `backend/app/ingestion/*`, `backend/tests/fixtures/statements/*` | Phase 1 | DONE — 81 tests at Phase 2 completion (cumulative suite now 127 passed) |
| Phase 3 — Extraction & Rule Graph | extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas) and rule graph models (ExtractionDraft lifecycle, RuleVersion, ClauseNode, AddendumNode) | Person B | `backend/app/extraction/*`, `backend/app/rules/*` | Phase 1 | DONE — B3 migration `0002_rule_graph.py` merged via `0003_merge_heads`; Person B committed (PR #3); 127 passed; ruff pre-existing I001/UP017 diagnostics non-blocking |
| Phase 4 — Engine & Reconciliation | money utilities, version resolution + addenda precedence, commission calculation, reconciliation engine, demo case test | Person C | `backend/app/engine/*`, `backend/tests/test_engine_*.py` | Phase 1, Phase 3 (decoupled via local dataclasses) | DONE — 25/25 `unittest` PASS; demo case included |
| Phase 5 — Exceptions & Query Drafts | exception agent: on discrepancy create Exception and draft formal query to cedant | Person D | `backend/app/exceptions/*`, `backend/alembic/versions/0002_exceptions_query_drafts.py` | Phase 1, Phase 4 | DONE — pytest 127 passed; demo overcharge 25,000,000 paise / 250,000 INR verified |
| Phase 6 — API Integration & Demo | FastAPI app skeleton, settings, routing; endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, query drafts | Person D | `backend/app/api/*`, `backend/app/main.py`, `backend/app/config/settings.py`, `backend/app/db/session.py` | Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 | PARTIAL (~67%) — 4 of 9 endpoints live; 5 return `501 service_not_available`; full demo pending; pytest 127 passed; Alembic offline upgrade passed; Ruff/mypy diagnostics |
| Phase 7 — Frontend scaffold | Scaffold React frontend: package.json, vite.config.ts, tsconfig.json, tsconfig.app.json, index.html, .env.example (verified /v1 proxy, `strict: true`, router & query deps) | Person E | `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/index.html`, `frontend/.env.example` | Phase 6 | DONE (`npm run build` PASS after clean `npm ci`) |
| Phase 8 — Frontend API client & data layer | API client, endpoints, types, query client, session store, demo fixture, hooks | Person E | `frontend/src/api/client.ts`, `frontend/src/api/endpoints.ts`, `frontend/src/types/api.ts`, `frontend/src/lib/queryClient.ts`, `frontend/src/lib/workspaceContext.ts`, `frontend/src/lib/workspaceStore.tsx`, `frontend/src/lib/demoFixture.ts`, `frontend/src/hooks/*` | Phase 7 | DONE (`tsc --noEmit` PASS) |
| Phase 9 — Frontend screens & components | Screens, components, integer paise/bps formatting, three-layer CSS theming | Person E | `frontend/src/pages/*`, `frontend/src/components/*`, `frontend/src/lib/format.ts`, `frontend/src/styles/*` | Phase 8 | DONE (`npm run lint` & `npm run build` PASS) |

## Phase Details

### Phase 1 — Foundation & Schema

Status: DONE.

Files: `backend/pyproject.toml`, `backend/app/config/settings.py`, `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial_schema.py`, `backend/app/db/base.py`, `backend/app/db/models.py`, `backend/app/db/session.py`.
Owner: Person D, with A1 authorized to establish the SQLAlchemy base and `RawDocument` / `Statement` models plus initial migration as a clean handoff (approved 2026-12-25).
Verify: `cd backend && .venv/bin/alembic upgrade head --sql` — PASS (offline SQL only). Sync `Base` (`DeclarativeBase`) and `get_session` yielding a synchronous `sqlalchemy.orm.Session` confirmed in `backend/app/db/base.py` and `backend/app/db/session.py`. Online PostgreSQL upgrade pending.

Note: the migration chain is `0001_initial_schema` → `0002_rule_graph` + `0002_exceptions_query_drafts` → `0003_merge_heads` (head).

### Phase 2 — Ingestion

Status: DONE.

Files: `backend/app/ingestion/*`, `backend/tests/fixtures/statements/*`.
Owner: Person A.
Verify: `cd backend && .venv/bin/python -m pytest -q` — 127 passed cumulatively (81 at Phase 2 completion).
Handoff to Person D: `backend/app/ingestion/service.py` exposes `IngestionService` for API wiring; `backend/app/ingestion/schemas.py` defines validated statement/EDGAR request schemas; `backend/app/db/models.py` defines `RawDocument` and `Statement`.

### Phase 3 — Extraction & Rule Graph

Status: DONE.

Files: `backend/app/extraction/*`, `backend/app/rules/` (models, schemas, service). There is no `backend/app/rule_graph/` directory.
Owner: Person B.
Verify: `cd backend && .venv/bin/python -m pytest -q` — 127 passed; `py_compile`/imports pass; `ruff` reports pre-existing `I001`/`UP017` diagnostics (non-blocking); `0002_rule_graph.py` merged via `0003_merge_heads`; Person B commit `c9833cc` and PR #3 merged.
Notes: the extraction and rules services are async and require an `AsyncSession`, while `backend/app/db/session.py` yields a synchronous `Session`; they are not wired into the live API (501). See `docs/ARCHITECTURE.md` Risks.

### Phase 4 — Engine & Reconciliation

Status: DONE (verified locally).

Files: `backend/app/engine/*` (`__init__.py`, `models.py`, `money.py`, `resolution.py`, `commission.py`, `reconcile.py`) and `backend/tests/test_engine_*.py`.
Owner: Person C.
Verify: `cd backend && .venv/bin/python -m unittest discover -s tests -v` — Ran 25 tests, OK (5 commission, 7 money, 7 reconcile, 6 resolution, incl. demo case); `python -m compileall -q backend/app/engine backend/tests` — PASS. (`uv` is available at `/usr/bin/uv`; verification used the project venv `backend/.venv`.)
Notes: Decoupled from Person B via immutable stdlib dataclass contracts in `backend/app/engine/models.py`. Sliding-scale loss-ratio formula remains TBD per `docs/OPEN_QUESTIONS.md` and raises `CommissionFormulaNotConfiguredError` (mapped to `ReconciliationStatus.UNABLE_TO_DETERMINE`).

### Phase 5 — Exceptions & Query Drafts

Status: DONE.

Files: `backend/app/exceptions/*`, `backend/alembic/versions/0002_exceptions_query_drafts.py`.
Owner: Person D.
Verify: `cd backend && .venv/bin/python -m pytest -q` — 127 passed, including the demo overcharge (25,000,000 paise / 250,000 INR). `create_exception` and `create_or_get_query_draft` live in `backend/app/exceptions/service.py`; the service is idempotent on repeat calls and the API returns 200 for a duplicate query draft (201 on creation).

### Phase 6 — API Integration & Demo

Status: PARTIAL (~67%; 4 of 9 endpoints live, 5 return `501 service_not_available`).

Files: `backend/app/api/*`, `backend/app/main.py`, `backend/app/config/settings.py`, `backend/app/db/session.py`.
Owner: Person D.
Verify: `cd backend && .venv/bin/python -m pytest -q` — 127 passed; `.venv/bin/alembic upgrade head --sql` — PASS (offline); `.venv/bin/ruff check .` — 21 errors, including 5 `I001`; `.venv/bin/mypy app` — 4 errors in 3 files.
Note: nine endpoints total: 4 live (`POST /v1/treaties`, `POST /v1/statements`, `POST /v1/exceptions`, `POST /v1/query-drafts`) and 5 stubbed `501 service_not_available` (`POST /v1/rules/extractions`, `POST /v1/rules/approvals/{extraction_id}`, `POST /v1/rule-versions/{version_id}/activate`, `POST /v1/reconcile`, `GET /v1/reconcile/{reconciliation_id}`) via `backend/app/api/ports.py`. Contract: ADR-006 Accepted. Full demo run pending B/C wiring. Activation is stricter than ADR-003 (checks all contract drafts), and `promote_to_rule_version` has a `date.today()` fallback for a missing `effective_from` — see `docs/ARCHITECTURE.md` Risks and the Deferred section below.

### Phase 7 — Frontend scaffold

Status: DONE (verified locally).

Files: `frontend/package.json`, `frontend/vite.config.ts`, `frontend/tsconfig.json`, `frontend/tsconfig.app.json`, `frontend/index.html`, `frontend/.env.example`.
Owner: Person E.
Verify: clean `npm ci` from `frontend/package-lock.json`, then `npm run build` — PASS. (The earlier partial `node_modules` lacked the declared `react-router`; a clean install fixed it.)
Installed `react-router` and `@tanstack/react-query`; enabled explicit `strict: true` in `tsconfig.app.json`; confirmed `/v1` → `http://localhost:8000` dev proxy and `VITE_API_BASE_URL=http://localhost:8000/v1`.

### Phase 8 — Frontend API client & data layer

Status: DONE (verified locally; live backend calls await Person D).

Files: `frontend/src/api/client.ts`, `frontend/src/api/endpoints.ts`, `frontend/src/types/api.ts`, `frontend/src/lib/queryClient.ts`, `frontend/src/lib/workspaceContext.ts`, `frontend/src/lib/workspaceStore.tsx`, `frontend/src/lib/demoFixture.ts`, `frontend/src/hooks/*`.
Owner: Person E.
Verify: `npx tsc -p tsconfig.app.json --noEmit` — PASS. (A bare `tsc --noEmit` at the repo root is vacuous because the root `tsconfig.json` has `files: []` and only project references; the app project must be checked explicitly.)

### Phase 9 — Frontend screens & components

Status: DONE (verified locally; live backend integration awaits Person D).

Files: `frontend/src/pages/*`, `frontend/src/components/*`, `frontend/src/lib/format.ts`, `frontend/src/styles/*`, `frontend/src/App.tsx`, `frontend/src/main.tsx`, `frontend/src/index.css`.
Owner: Person E.
Verify: `npm run lint` (oxlint, 0 warnings / 0 errors) and `npm run build` (`tsc -b && vite build`) — PASS after a clean `npm ci`. The build initially failed only because `node_modules` lacked the declared `react-router`; after `npm ci` from `package-lock.json`, `tsc -b && vite build` exits 0.

## Audit Findings

Audit result for Person C (Phase 4 engine) and Person E (Phases 7–9 frontend): APPROVED (0 BLOCKER, 0 MAJOR; 5 MINOR, 2 NIT).

Person C (Phase 4): all 5 tasks complete; engine tests 25/25 pass; demo case verified. Person E (Phases 7–9): all tasks present and verified (tsc, oxlint, build pass).

- E2-001 (MINOR): `parseRupeesToPaise` accepts malformed comma placement; should reject — `frontend/src/lib/format.ts`.
- E2-002 (MINOR): frontend API request types omit the backend `max_length=36` constraints on some ID fields — `frontend/src/types/api.ts` vs `backend/app/api/schemas.py`.
- E3-001 (MINOR): demo fixture query-draft wording and discrepancy summary do not match backend deterministic generation — `frontend/src/lib/demoFixture.ts` vs `backend/app/exceptions/service.py` / `backend/app/engine/reconcile.py`.
- E4-001 (MINOR): discrepancy banner status derived only from commission difference, not actual discrepancy kind — `frontend/src/pages/ReconciliationResults.tsx`.
- E4-002 (MINOR): activation-by-ID form fabricates a placeholder `RuleVersionRead` — `frontend/src/pages/RuleManagement.tsx`.
- E5-001 (NIT): `formatPaise` docstring example does not match actual output — `frontend/src/lib/format.ts`.
- E5-002 (NIT): `frontend/src/App.css` is unused (remove or wire).

## Deferred / Outstanding

- Approve ADR-002 and ADR-003, then align implementation: activation scope (all contract drafts vs. only drafts contained in the rule version) and the `date.today()` fallback for a missing `effective_from`.
- Verify migrations against an online PostgreSQL database; current verification is offline SQL generation only.
- Add functional tests that import `app/rules/models.py` and exercise the approval state machine and activation preconditions.
- Lint/type diagnostics: `ruff check .` reports 21 pre-existing errors (including 5 I001); `mypy app` reports 4 diagnostics in 3 files (non-blocking).
- Fix the `uuid.UUID` vs `String(36)` foreign-key type mismatch before enabling relational FKs.
- Run a real end-to-end demo with the frontend against a live backend (pending Phase 6 endpoint wiring; 5 endpoints still return `501 service_not_available`).
- Sliding-scale commission formula: TBD per `docs/OPEN_QUESTIONS.md` — open question, pending final approval. The commission module raises `CommissionFormulaNotConfiguredError` when sliding-scale bands are requested without an approved formula spec.
- Retention and deletion policy: not yet implemented; no deletion endpoint defined; document confidentiality controls defined but not fully enforced.
- Legal sufficiency of the query draft wording: partially approved per ADR-006; template wording is deterministic with integer paise-to-INR formatting (no LLM, no external delivery).
- Backend engine test gaps (minor, non-blocking): addenda effective-window exclusion tests; invalid window on non-matching records; zero-premium with loss>0; rate>10000 rejection test; missing clause path; non-integer paise inputs; `stated_premium_paise`/`stated_loss_paise` overrides.
- Frontend has no automated tests (build/lint pass only).

## Note

All paths are repository-root-relative (for example `backend/app/engine/resolution.py` and `frontend/src/pages/RuleManagement.tsx`). `backend/app/rules/` is the rule-graph location; there is no `app/rule_graph/` directory. This plan describes the merged `main` state as of the current documentation pass.
