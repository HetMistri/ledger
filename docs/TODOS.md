# Todos

## How to read

Each person owns a slice. Dependencies: C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last.

## Person A — Ingestion & Data

- A1: ingestion package: accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata. — Verified (2026-12-25; reference-only EDGAR, private local storage; `backend/app/ingestion/`)
- A2: synthetic quarterly cedant statement fixtures for demo and tests. — Verified (2026-12-25; `backend/tests/fixtures/statements/`, exposed via `app.ingestion.fixtures`)
- A3: statement schema definition. — Verified (2026-12-25; integer paise INR, `rate_bps`, strict Pydantic v2; see docs/OPEN_QUESTIONS.md)

## Person B — Extraction & Rule Graph

- B1: extraction package: prompt templates, provider-agnostic LLM client, Pydantic output schemas for clause/addendum/statement extraction drafts.
- B2: rule graph models: ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine.

## Person C — Deterministic Engine

- [x] C1: money utilities: integer paise and basis-point arithmetic helpers (`backend/app/engine/money.py`; zero floats, rejects `float`/`bool`, strict rounding modes, comma/currency validation).
- [x] C2: version resolution algorithm + addenda override precedence (`backend/app/engine/resolution.py`; ADR-002 exact algorithm, inclusive boundary dates, plain `date` validation, inactive rule exclusion, tie detection, override & additive merge, citations).
- [x] C3: commission calculation from active clause version + addenda (`backend/app/engine/commission.py`; layer-by-layer addendum precedence, exact integer paise math; sliding-scale loss ratio formula remains TBD per `docs/OPEN_QUESTIONS.md` and raises `CommissionFormulaNotConfiguredError`).
- [x] C4: reconciliation engine: compare computed vs stated; emit `ReconciliationResult` with citations (`backend/app/engine/reconcile.py`, `backend/app/engine/models.py`, `backend/app/engine/__init__.py`; all 5 statuses per AGENTS.md §10, deterministic SHA-256 ID).
- [x] C5: demo case test: 32.5% stated vs 30% required → 25,000,000 paise (250,000 INR) overcharge with overriding addendum + base clause citations (`backend/tests/test_engine_*.py`; 25/25 `unittest` tests PASS).

## Person D — API, Exceptions, Query Drafts, Docs

- D1: FastAPI app skeleton, settings, routing; endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts. — Verified (2026-12-25; ADR-006 Accepted, auth mode, error envelope, B/C ports returning 501; `backend/app/api/*`, `app/main.py`, `app/config/settings.py`, `app/db/session.py`)
- D2: exception agent: on discrepancy create Exception and draft formal query to cedant. — Verified (2026-12-25; `ExceptionRecord`/`QueryDraft`, migration `0002_exceptions_query_drafts.py`, deterministic integer-paise template wording, demo overcharge test)
- D3: create this doc set: README, ARCHITECTURE, IMPLEMENTATION_PLAN, TODOS, OPEN_QUESTIONS, ADRs. — Verified (2026-12-25; synced with D1/D2 and `docs/adr/ADR-006-api-contract.md`)

## Person E — Frontend

- [x] E1: Frontend scaffold (files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/tsconfig.app.json, frontend/index.html, frontend/.env.example; installed `react-router` and `@tanstack/react-query`; verified `/v1` proxy, `"strict": true`, and `npm run build`).
- [x] E2: API client & types (files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts; aligned with accepted ADR-006 error envelope, `application/octet-stream` treaty upload, strict Person A `StatementDocument`, in-memory Bearer token, and `501` handling; verified `tsc --noEmit` clean).
- [x] E3: Data layer (files: frontend/src/lib/queryClient.ts, frontend/src/lib/workspaceContext.ts, frontend/src/lib/workspaceStore.tsx, frontend/src/lib/demoFixture.ts, frontend/src/hooks/useTreatyLedger.ts, frontend/src/hooks/useTheme.ts, frontend/src/hooks/index.ts; stale-while-revalidate enabled; demo fixture matches Person A `demo_overcharge.json`).
- [x] E4: Screens (files: frontend/src/pages/Dashboard.tsx, frontend/src/pages/RuleManagement.tsx, frontend/src/pages/ReconciliationResults.tsx, frontend/src/pages/ExceptionsQueryDrafts.tsx, frontend/src/pages/DemoPanel.tsx, frontend/src/pages/index.ts, frontend/src/App.tsx, frontend/src/main.tsx; includes in-memory Bearer token modal; verified `npm run build` and `oxlint`).
- [x] E5: Components + format + theming (files: frontend/src/components/*, frontend/src/lib/format.ts, frontend/src/styles/tokens.css, frontend/src/styles/themes.css, frontend/src/styles/components.css, frontend/src/index.css; ADR-006 `Citation` & `ErrorState` updated; pure integer/BigInt paise and bps arithmetic verified via assertions).

Frontend tasks E1–E5 were delivered on `feat/person-e-frontend` in commit `8bfaf54`; the API client covers the 9 documented endpoints and guards against duplicate `/v1` prefixes.
