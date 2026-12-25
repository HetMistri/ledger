# Todos

## How to read

Each person owns a slice. Dependencies: C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last.

## Person A — Ingestion & Data

- A1: ingestion package: accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata.
- A2: synthetic quarterly cedant statement fixtures for demo and tests.
- A3: statement schema definition - documented as open question (see docs/OPEN_QUESTIONS.md).

## Person B — Extraction & Rule Graph

- B1: extraction package: prompt templates, provider-agnostic LLM client, Pydantic output schemas for clause/addendum/statement extraction drafts.
- B2: rule graph models: ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine.

## Person C — Deterministic Engine

- [x] C1: money utilities: integer paise and basis-point arithmetic helpers (`backend/app/engine/money.py`; zero floats, rejects `float`/`bool`, strict rounding modes, comma/currency validation).
- [x] C2: version resolution algorithm + addenda override precedence (`backend/app/engine/resolution.py`; ADR-002 exact algorithm, inclusive boundary dates, plain `date` validation, inactive rule exclusion, tie detection, override & additive merge, citations).
- [x] C3: commission calculation from active clause version + addenda (`backend/app/engine/commission.py`; layer-by-layer addendum precedence, exact integer paise math; sliding-scale loss ratio formula remains TBD per `docs/OPEN_QUESTIONS.md` and raises `CommissionFormulaNotConfiguredError`).
- [x] C4: reconciliation engine: compare computed vs stated; emit `ReconciliationResult` with citations (`backend/app/engine/reconcile.py`, `backend/app/engine/models.py`, `backend/app/engine/__init__.py`; all 5 statuses per AGENTS.md §10, deterministic SHA-256 ID).
- [x] C5: demo case test: 32.5% stated vs 30% required → 25,000,000 paise (250,000.00 major units) overcharge with overriding addendum + base clause citations (`backend/tests/test_engine_*.py`; 25/25 `unittest` tests PASS; `uv`/`pytest`/`ruff`/`mypy` not installed in local env).

## Person D — API, Exceptions, Query Drafts, Docs

- D1: FastAPI app skeleton, settings, routing; endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts.
- D2: exception agent: on discrepancy create Exception and draft formal query to cedant.
- D3: create this doc set: README, ARCHITECTURE, IMPLEMENTATION_PLAN, TODOS, OPEN_QUESTIONS, ADRs.

## Person E — Frontend

- E1: Frontend scaffold (files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example; deps: Phase 6; done when `npm run build` succeeds).
- E2: API client & types (files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts; deps: E1; done when `tsc --noEmit` clean).
- E3: Data layer (files: frontend/src/lib/queryClient.ts, frontend/src/hooks/*; deps: E2).
- E4: Screens (files: frontend/src/pages/*: Dashboard, Rule Management, Reconciliation Results, Exceptions & Query Drafts, DemoPanel; deps: E3).
- E5: Components + format (files: frontend/src/components/*, frontend/src/lib/format.ts; deps: E3).
