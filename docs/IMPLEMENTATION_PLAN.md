# Implementation Plan

## Overview

Phased plan. Phases are sequential due to data dependencies: ingestion before extraction; rule graph before engine; engine before reconciliation and exceptions; API integration last. C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last. File paths below reflect actual existing files where the scaffold exists, and planned structure elsewhere.

## Phase Plan

| Phase | Scope | Owner person(s) | Files | Dependencies | Verification |
| --- | --- | --- | --- | --- | --- |
| Phase 1 — Foundation & Schema | Project scaffolding: pyproject.toml, app/config/settings.py, initial Alembic schema; A1 handoff: SQLAlchemy base/models for RawDocument and Statement, alembic.ini, initial migration | Person D (with A1 handoff models) | pyproject.toml, app/config/settings.py, alembic.ini, alembic/versions/0001_initial_schema.py, app/db/* | — | alembic upgrade head --sql (verified); online PostgreSQL upgrade pending |
| Phase 2 — Ingestion | accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata; statement schema and synthetic fixtures | Person A | app/ingestion/*, tests/fixtures/statements/* | Phase 1 | pytest (81 passed, 1 POSIX-only skip) |
| Phase 3 — Extraction & Rule Graph | extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas) and rule graph models (ExtractionDraft lifecycle, RuleVersion, ClauseNode, AddendumNode) | Person B | app/extraction/*, app/rules/* | Phase 1 | pytest |
| Phase 4 — Engine & Reconciliation | money utilities, version resolution + addenda precedence, commission calculation, reconciliation engine, demo case test | Person C | backend/app/engine/*, backend/tests/test_engine_*.py | Phase 1, Phase 3 (decoupled via local dataclasses pending Person B) | DONE (25/25 `unittest` PASS; demo case included) |
| Phase 5 — Exceptions & Query Drafts | exception agent: on discrepancy create Exception and draft formal query to cedant | Person D | backend/app/exceptions/*, backend/alembic/versions/0002_exceptions_query_drafts.py | Phase 1, Phase 4 | pytest (demo overcharge 25,000,000 paise / 250,000 INR verified) |
| Phase 6 — API Integration & Demo | FastAPI app skeleton, settings, routing; endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, query drafts | Person D | backend/app/api/*, backend/app/main.py, backend/app/config/settings.py, backend/app/db/session.py | Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 | Current merged tree: pytest (127 passed), Alembic offline upgrade passed; Ruff and mypy report unresolved diagnostics; full demo run pending B/C |
| Phase 7 — Frontend scaffold | Scaffold React frontend: package.json, vite.config.ts, tsconfig.json, tsconfig.app.json, index.html, .env.example (verified /v1 proxy, `strict: true`, router & query deps) | Person E | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/tsconfig.app.json, frontend/index.html, frontend/.env.example | Phase 6 | DONE (`npm run build` PASS) |
| Phase 8 — Frontend API client & data layer | API client, endpoints, types, query client, session store, demo fixture, hooks | Person E | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/lib/workspaceContext.ts, frontend/src/lib/workspaceStore.tsx, frontend/src/lib/demoFixture.ts, frontend/src/hooks/* | Phase 7 | DONE (`tsc --noEmit` PASS) |
| Phase 9 — Frontend screens & components | Screens, components, integer paise/bps formatting, three-layer CSS theming | Person E | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts, frontend/src/styles/* | Phase 8 | DONE (`npm run lint` & `npm run build` PASS) |

## Phase Details

### Phase 1 — Foundation & Schema

Files: pyproject.toml, app/config/settings.py, alembic.ini, alembic/env.py, alembic/versions/0001_initial_schema.py, app/db/base.py, app/db/models.py, app/db/session.py.
Owner: Person D, with A1 authorized to establish the SQLAlchemy base and `RawDocument` / `Statement` models plus initial migration as a clean handoff (approved 2026-12-25).
Verify: `uv run alembic upgrade head --sql` (verified); online PostgreSQL upgrade pending.

### Phase 2 — Ingestion

Files: app/ingestion/*.
Owner: Person A.
Verify: pytest.
Handoff to Person D: `app/ingestion/service.py` exposes `IngestionService` for API wiring; `app/ingestion/schemas.py` defines validated statement/EDGAR request schemas; `app/db/models.py` defines `RawDocument` and `Statement`.

### Phase 3 — Extraction & Rule Graph

Files: app/extraction/*, app/rules/*.
Owner: Person B.
Verify: pytest.

### Phase 4 — Engine & Reconciliation

Status: DONE (verified locally; Person B rule-graph adapters pending).
Files: `backend/app/engine/*` (`__init__.py`, `models.py`, `money.py`, `resolution.py`, `commission.py`, `reconcile.py`) and `backend/tests/test_engine_*.py`.
Owner: Person C.
Verify: `python -m unittest discover -s backend/tests -v` — PASS (25/25 incl. demo case); `python -m compileall -q backend/app/engine backend/tests` — PASS. (`uv`/`pytest`/`ruff`/`mypy` are not installed locally; tests use stdlib `unittest.TestCase`, compatible with `pytest`).
Notes: Decoupled from Person B via immutable stdlib dataclass contracts in `app/engine/models.py`. Sliding-scale loss-ratio formula remains TBD per `docs/OPEN_QUESTIONS.md` and raises `CommissionFormulaNotConfiguredError` (mapped to `ReconciliationStatus.UNABLE_TO_DETERMINE`).

### Phase 5 — Exceptions & Query Drafts

Files: app/exceptions/*, alembic/versions/0002_exceptions_query_drafts.py.
Owner: Person D.
Verify: `uv run pytest -q` (incl. demo overcharge: 25,000,000 paise / 250,000 INR).

### Phase 6 — API Integration & Demo

Files: app/api/*, app/main.py, app/config/settings.py, app/db/session.py.
Owner: Person D.
Verify: `uv run pytest -q` (127 passed), `uv run alembic upgrade head --sql` (passed); `uv run ruff check .` and `uv run mypy app` report unresolved diagnostics. Contract: ADR-006 Accepted. Five B/C-dependent endpoints return `501 service_not_available` until Person B/C land; full demo run pending B/C.

### Phase 7 — Frontend scaffold

Status: DONE (verified locally).
Files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/tsconfig.app.json, frontend/index.html, frontend/.env.example.
Owner: Person E.
Verify: `npm run build` — PASS.
Installed `react-router` and `@tanstack/react-query`; enabled explicit `strict: true` in `tsconfig.app.json`; confirmed `/v1` → `http://localhost:8000` dev proxy and `VITE_API_BASE_URL=http://localhost:8000/v1`.

### Phase 8 — Frontend API client & data layer

Status: DONE (verified locally; live backend calls await Person D).
Files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/lib/workspaceContext.ts, frontend/src/lib/workspaceStore.tsx, frontend/src/lib/demoFixture.ts, frontend/src/hooks/*.
Owner: Person E.
Verify: `tsc --noEmit` — PASS (0 errors).

### Phase 9 — Frontend screens & components

Status: DONE (verified locally; live backend integration awaits Person D).
Files: frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts, frontend/src/styles/*, frontend/src/App.tsx, frontend/src/main.tsx, frontend/src/index.css.
Owner: Person E.
Verify: `npm run lint` (`oxlint`, 0 warnings / 0 errors) and `npm run build` (`tsc -b && vite build`) — PASS.

Note: file paths reflect actual existing files where the scaffold exists, and planned structure elsewhere.
