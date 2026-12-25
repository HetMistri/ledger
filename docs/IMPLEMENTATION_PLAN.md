# Implementation Plan

## Overview

Phased plan. Phases are sequential due to data dependencies: ingestion before extraction; rule graph before engine; engine before reconciliation and exceptions; API integration last. C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last. File paths below reflect actual existing files where the scaffold exists, and planned structure elsewhere.

## Phase Plan

| Phase | Scope | Owner person(s) | Files | Dependencies | Verification |
| --- | --- | --- | --- | --- | --- |
| Phase 1 — Foundation & Schema | Project scaffolding: pyproject.toml, app/config/settings.py, initial Alembic schema; A1 handoff: SQLAlchemy base/models for RawDocument and Statement, alembic.ini, initial migration | Person D (with A1 handoff models) | pyproject.toml, app/config/settings.py, alembic.ini, alembic/versions/0001_initial_schema.py, app/db/* | — | mypy app clean; alembic upgrade head --sql (verified); online PostgreSQL upgrade pending |
| Phase 2 — Ingestion | accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata; statement schema and synthetic fixtures | Person A | app/ingestion/*, tests/fixtures/statements/* | Phase 1 | pytest (81 passed, 1 POSIX-only skip) |
| Phase 3 — Extraction & Rule Graph | extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas) and rule graph models (ExtractionDraft lifecycle, RuleVersion, ClauseNode, AddendumNode) | Person B | app/extraction/*, app/rules/* | Phase 1 | pytest |
| Phase 4 — Engine & Reconciliation | money utilities, version resolution + addenda precedence, commission calculation, reconciliation engine, demo case test | Person C | app/engine/* | Phase 1, Phase 3 | pytest (incl. demo case) |
| Phase 5 — Exceptions & Query Drafts | exception agent: on discrepancy create Exception and draft formal query to cedant | Person D | app/exceptions/*, alembic/versions/0002_exceptions_query_drafts.py | Phase 1 | pytest (demo overcharge 25,000,000 paise / 250,000 INR verified) |
| Phase 6 — API Integration & Demo | FastAPI app skeleton, settings, routing; endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, query drafts | Person D | app/api/*, app/main.py, app/config/settings.py, app/db/session.py | Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 | pytest (101 passed, 1 POSIX-only skip), ruff, mypy app; full demo run pending B/C |
| Phase 7 — Frontend scaffold | Scaffold React frontend: package.json, vite.config.ts, tsconfig.json, index.html, .env.example (Vite-created; verify/adjust /v1 proxy + .env.example) | Person E | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example | Phase 6 | npm run build |
| Phase 8 — Frontend API client & data layer | API client, endpoints, types, query client, hooks | Person E | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/hooks/* | Phase 7 | tsc --noEmit |
| Phase 9 — Frontend screens & components | Screens & components; E4 (pages) and E5 (components) have disjoint write sets and may be parallel | Person E | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts | Phase 8 | npm run build |

## Phase Details

### Phase 1 — Foundation & Schema

Files: pyproject.toml, app/config/settings.py, alembic.ini, alembic/env.py, alembic/versions/0001_initial_schema.py, app/db/base.py, app/db/models.py, app/db/session.py.
Owner: Person D, with A1 authorized to establish the SQLAlchemy base and `RawDocument` / `Statement` models plus initial migration as a clean handoff (approved 2026-12-25).
Verify: `uv run mypy app` (clean), `uv run alembic upgrade head --sql` (verified); online PostgreSQL upgrade pending.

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

Files: app/engine/*.
Owner: Person C.
Verify: pytest (incl. demo case).

### Phase 5 — Exceptions & Query Drafts

Files: app/exceptions/*, alembic/versions/0002_exceptions_query_drafts.py.
Owner: Person D.
Verify: `uv run pytest -q` (incl. demo overcharge: 25,000,000 paise / 250,000 INR).

### Phase 6 — API Integration & Demo

Files: app/api/*, app/main.py, app/config/settings.py, app/db/session.py.
Owner: Person D.
Verify: `uv run pytest -q` (101 passed, 1 POSIX-only skip), `uv run ruff check .`, `uv run mypy app`, `uv run alembic upgrade head --sql`. Contract: ADR-006 Accepted. Five B/C-dependent endpoints return `501 service_not_available` until Person B/C land; full demo run pending B/C.

### Phase 7 — Frontend scaffold

Files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example.
Owner: Person E.
Verify: npm run build.
Note: scaffold files already exist from Vite creation; verify vite.config.ts has /v1 proxy and frontend/.env.example exists.
Note: these files now exist (Vite-created). `frontend/vite.config.ts` needs the `/v1` → `http://localhost:8000` dev proxy added; `frontend/.env.example` needs `VITE_API_BASE_URL=http://localhost:8000/v1`. Adjust as needed rather than re-scaffolding.

### Phase 8 — Frontend API client & data layer

Files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/hooks/*.
Owner: Person E.
Verify: tsc --noEmit.

### Phase 9 — Frontend screens & components

Files: frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts.
Owner: Person E.
Verify: npm run build.

Note: file paths reflect actual existing files where the scaffold exists, and planned structure elsewhere.
