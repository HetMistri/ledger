# Todos

## How to read

Each person owns a slice. Dependencies: C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last.

## Person A — Ingestion & Data

Phase ownership: Phase 2 — Ingestion (all tasks below).

- A1: ingestion package: accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata. — Phase 2
- A2: synthetic quarterly cedant statement fixtures for demo and tests. — Phase 2
- A3: statement schema definition - documented as open question (see docs/OPEN_QUESTIONS.md). — Phase 2

## Person B — Extraction & Rule Graph

Phase ownership: Phase 3 — Extraction & Rule Graph (all tasks below).

- B1: extraction package: prompt templates, provider-agnostic LLM client, Pydantic output schemas for clause/addendum/statement extraction drafts. — Phase 3
- B2: rule graph models: ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine. — Phase 3
- B3: Alembic migration 0002_rule_graph.py → alembic/versions/0002_rule_graph.py (creates extraction_drafts, rule_versions, clause_nodes, addendum_nodes). — Phase 3 — Status: IMPLEMENTED (committed, pushed on branch person-b-extraction-rule-graph)

## Person C — Deterministic Engine

Phase ownership: Phase 4 — Engine & Reconciliation (all tasks below).

- C1: money utilities: integer paise arithmetic helpers. — Phase 4
- C2: version resolution algorithm + addenda override precedence. — Phase 4
- C3: commission calculation from active clause version + addenda; sliding-scale loss ratio - formula TBD per open questions. — Phase 4
- C4: reconciliation engine: compare computed vs stated; emit ReconciliationResult with citations. — Phase 4
- C5: demo case test: 32.5% stated vs 30% required → $250,000 overcharge with clause citation. — Phase 4

## Person D — API, Exceptions, Query Drafts, Docs

Phase ownership: Phases 1, 5, and 6 for build tasks; D3 is cross-cutting documentation spanning those phases.

- D1: FastAPI app skeleton, settings, routing; endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts. — Phases 1 and 6 (D1a–D1c Phase 1; D1d–D1e Phase 6)
- D2: exception agent: on discrepancy create Exception and draft formal query to cedant. — Phase 5 (D2a–D2c); endpoint contracts feed Phase 6 (D1d)
- D3: create this doc set: README, ARCHITECTURE, IMPLEMENTATION_PLAN, TODOS, OPEN_QUESTIONS, ADRs. — Docs for Phases 1, 5, 6; final doc sync after Phase 6

## Person E — Frontend

Phase ownership: Phases 7, 8, and 9.

- E1: Frontend scaffold (files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example; deps: Phase 6; done when `npm run build` succeeds). — Phase 7 (E1a–E1d: verify/adjust vite proxy, .env.example, tsconfigs, index.html)
- E2: API client & types (files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts; deps: E1; done when `tsc --noEmit` clean). — Phase 8
- E3: Data layer (files: frontend/src/lib/queryClient.ts, frontend/src/hooks/*; deps: E2). — Phase 8
- E4: Screens (files: frontend/src/pages/*: Dashboard, Rule Management, Reconciliation Results, Exceptions & Query Drafts, DemoPanel; deps: E3). — Phase 9
- E5: Components + format (files: frontend/src/components/*, frontend/src/lib/format.ts; deps: E3). — Phase 9

## Phase-to-Person Task Distribution

Each phase has one owner. Task IDs below map to the per-person lists above; sub-IDs (D1a–D1e, E1a–E1e) refine the parent tasks. Coverage: Phase 1 (D), 2 (A), 3 (B), 4 (C), 5 (D), 6 (D), 7 (E), 8 (E), 9 (E) — all nine phases represented.

### Phase 1 — Foundation & Schema — Owner: Person D

- D1a: Project scaffolding (pyproject.toml, app/config/settings.py)
- D1b: alembic.ini + alembic/versions/0001_initial_schema.py
- D1c: backend/.env.example
- Verification: uv run alembic upgrade head

### Phase 2 — Ingestion — Owner: Person A

- A1: Ingestion package (accept treaty files / EDGAR / statement JSON; store raw payload with checksum + metadata) → app/ingestion/*
- A2: Synthetic quarterly cedant statement fixtures → tests/fixtures/
- A3: Statement schema definition (minimal: premium_paise, loss_ratio_bps, commission_rate_bps, currency, line_items) → app/ingestion/schemas.py
- Verification: pytest

### Phase 3 — Extraction & Rule Graph — Owner: Person B

- B1: Extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas for clause/addendum/statement) → app/extraction/*
- B2: Rule graph models (ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine) → app/rules/*
- B3: Alembic migration 0002_rule_graph.py → alembic/versions/0002_rule_graph.py
- Status: IMPLEMENTED — all complete, committed, pushed (branch person-b-extraction-rule-graph)
- Verification: py_compile, import, ruff, black — all PASS

### Phase 4 — Engine & Reconciliation — Owner: Person C

- C1: Money utilities (integer paise arithmetic helpers) → app/engine/money.py
- C2: Version resolution algorithm + addenda override precedence → app/engine/version_resolution.py
- C3: Commission calculation from active clause version + addenda; sliding-scale loss ratio → app/engine/commission.py
- C4: Reconciliation engine (compare computed vs stated; emit ReconciliationResult with citations) → app/engine/reconciliation.py
- C5: Demo case test (32.5% stated vs 30% required → $250,000 overcharge with clause citation) → tests/engine/test_demo.py
- Verification: pytest (incl. demo case)

### Phase 5 — Exceptions & Query Drafts — Owner: Person D

- D2a: Exception agent (on discrepancy, create Exception) → app/exceptions/exception_agent.py
- D2b: Query drafter (draft formal query to cedant per Exception) → app/exceptions/query_drafter.py
- D2c: API endpoints for /v1/exceptions and /v1/query-drafts
- Verification: pytest

### Phase 6 — API Integration & Demo — Owner: Person D

- D1: FastAPI app skeleton, settings, routing (reuse from Phase 1) → app/api/
- D1d: All 9 endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts
- D1e: Integration tests + demo run
- Verification: integration tests + demo run

### Phase 7 — Frontend scaffold — Owner: Person E

- E1a: Verify/adjust frontend/vite.config.ts with /v1 → http://localhost:8000 dev proxy
- E1b: Verify frontend/.env.example with VITE_API_BASE_URL=http://localhost:8000/v1
- E1c: Verify frontend/tsconfig.json, tsconfig.app.json, tsconfig.node.json
- E1d: Verify frontend/index.html
- Verification: npm run build

### Phase 8 — Frontend API client & data layer — Owner: Person E

- E2: API client & types → frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts
- E3: Data layer → frontend/src/lib/queryClient.ts, frontend/src/hooks/*
- Verification: tsc --noEmit

### Phase 9 — Frontend screens & components — Owner: Person E

- E4: Screens → frontend/src/pages/* (Dashboard, RuleManagement, ReconciliationResults, ExceptionsQueryDrafts, DemoPanel)
- E5: Components + format → frontend/src/components/*, frontend/src/lib/format.ts
- E4/E5 disjoint write sets — may run in parallel
- Verification: npm run build

## End-to-End Phase Tracking

### Phase-by-Phase Status

| Phase | Name | Owner | Status | Key Files | Verification |
|---|---|---|---|---|---|
| 1 | Foundation & Schema | Person D | In Progress | pyproject.toml, app/config/settings.py, alembic.ini, alembic/versions/0001_initial_schema.py, alembic/env.py | DB connection not verified |
| 2 | Ingestion | Person A | Not Started | app/ingestion/ | Not applicable |
| 3 | Extraction & Rule Graph | Person B | Implemented | app/extraction/, app/rule_graph/ | All deliverables complete, committed, pushed (branch: person-b-extraction-rule-graph) |
| 4 | Engine & Reconciliation | Person C | Not Started | app/engine/ | Not applicable |
| 5 | Exceptions & Query Drafts | Person D | Not Started | app/exceptions/ | Not applicable |
| 6 | API Integration & Demo | Person D | Not Started | app/api/ | Not applicable |
| 7 | Frontend scaffold | Person E | In Progress | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example | Vite scaffold exists, not verified (`npm run build` unconfirmed) |
| 8 | Frontend API client & data layer | Person E | Not Started | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/hooks/* | Not applicable |
| 9 | Frontend screens & components | Person E | Not Started | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts | Not applicable |

### Per-Person Summary

| Person | Phases Owned | Status | Deliverables Complete |
|---|---|---|---|
| Person A | Phase 2 | Not Started | 0 / 1 |
| Person B | Phase 3 | Implemented | 1 / 1 (B1, B2) |
| Person C | Phase 4 | Not Started | 0 / 1 |
| Person D | Phases 1, 5, 6 | In Progress | 0 / 3 (Phase 1 partial) |
| Person E | Phases 7, 8, 9 | In Progress | 0 / 3 (Phase 7 partial) |

### Dependency Chain

```
Phase 1 (Foundation & Schema) ──► Phase 2 (Ingestion) ──► Phase 4 (Engine & Reconciliation)
        │                                    │                          │
        │                                    ▼                          ▼
        │                            Phase 3 (Extraction & Rule Graph) ──► Phase 5 (Exceptions & Query Drafts)
        │                                                                  │
        │                                                                  ▼
        └──────────────────────────────────────────────────────────────► Phase 6 (API Integration & Demo)
                                                                             │
                                                                             ▼
                                                                  Phase 7 (Frontend scaffold)
                                                                             │
                                                                             ▼
                                                                  Phase 8 (Frontend API client & data layer)
                                                                             │
                                                                             ▼
                                                                  Phase 9 (Frontend screens & components)
```

Phase 4 depends on Phase 3. Phase 5 depends on Phases 3 and 4. Phase 6 depends on Phases 1, 2, 3, 4, 5. Phases 7–9 are sequential on the frontend side and depend on Phase 6 (backend API). E4 (screens) and E5 (components) within Phase 9 have disjoint write sets and may execute in parallel.
