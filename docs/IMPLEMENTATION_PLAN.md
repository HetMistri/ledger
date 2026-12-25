# Implementation Plan

## Overview

Phased plan. Phases are sequential due to data dependencies: ingestion before extraction; rule graph before engine; engine before reconciliation and exceptions; API integration last. C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last. File paths below reflect actual existing files where the scaffold exists, and planned structure elsewhere.

## Phase Plan

| Phase | Scope | Owner person(s) | Files | Dependencies | Verification |
| --- | --- | --- | --- | --- | --- |
| Phase 1 — Foundation & Schema | Project scaffolding: pyproject.toml, app/config/settings.py, initial Alembic schema | Person D | pyproject.toml, app/config/settings.py, alembic/versions/0001_initial_schema.py | — | uv run alembic upgrade head |
| Phase 2 — Ingestion | accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata | Person A | app/ingestion/* | Phase 1 | pytest |
| Phase 3 — Extraction & Rule Graph | extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas) and rule graph models (ExtractionDraft lifecycle, RuleVersion, ClauseNode, AddendumNode) | Person B | app/extraction/*, app/rules/* | Phase 1 | pytest |
| Phase 4 — Engine & Reconciliation | money utilities, version resolution + addenda precedence, commission calculation, reconciliation engine, demo case test | Person C | backend/app/engine/*, backend/tests/test_engine_*.py | Phase 1, Phase 3 (decoupled via local dataclasses pending Person B) | DONE (25/25 `unittest` PASS; `pytest` pending env setup) |
| Phase 5 — Exceptions & Query Drafts | exception agent: on discrepancy create Exception and draft formal query to cedant | Person D | app/exceptions/* | Phase 1, Phase 4 | pytest |
| Phase 6 — API Integration & Demo | FastAPI app skeleton, settings, routing; endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, query drafts | Person D | app/api/* | Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 | integration tests + demo run |
| Phase 7 — Frontend scaffold | Scaffold React frontend: package.json, vite.config.ts, tsconfig.json, index.html, .env.example (Vite-created; verify/adjust /v1 proxy + .env.example) | Person E | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example | Phase 6 | npm run build |
| Phase 8 — Frontend API client & data layer | API client, endpoints, types, query client, hooks | Person E | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/hooks/* | Phase 7 | tsc --noEmit |
| Phase 9 — Frontend screens & components | Screens & components; E4 (pages) and E5 (components) have disjoint write sets and may be parallel | Person E | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts | Phase 8 | npm run build |

## Phase Details

### Phase 1 — Foundation & Schema

Files: pyproject.toml, app/config/settings.py, alembic/versions/0001_initial_schema.py.
Owner: Person D.
Verify: uv run alembic upgrade head.

### Phase 2 — Ingestion

Files: app/ingestion/*.
Owner: Person A.
Verify: pytest.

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

Files: app/exceptions/*.
Owner: Person D.
Verify: pytest.

### Phase 6 — API Integration & Demo

Files: app/api/*.
Owner: Person D.
Verify: integration tests + demo run.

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
