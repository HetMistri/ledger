# Todos

## How to read

Each person owns a slice. Dependencies: C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last.

## Person A — Ingestion & Data

Phase ownership: Phase 2 — Ingestion (all tasks below).

Status: DONE — Deliverables: 3/3 (A1, A2, A3).

- A1: ingestion package: accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata. — Phase 2
- A2: synthetic quarterly cedant statement fixtures for demo and tests. — Phase 2
- A3: statement schema definition - documented as open question (see docs/OPEN_QUESTIONS.md). — Phase 2

## Person B — Extraction & Rule Graph

Phase ownership: Phase 3 — Extraction & Rule Graph (all tasks below).

Status: IMPLEMENTED — Deliverables: 3/3 (B1, B2, B3); multi-provider LLM support complete (OpenAI/Anthropic/Gemini/Kilo via `create_llm_provider()` factory).

- B1: extraction package: prompt templates, provider-agnostic LLM client, Pydantic output schemas, multi-provider adapters OpenAI/Anthropic/Gemini/Kilo via `create_llm_provider()` factory for clause/addendum/statement extraction drafts. — Phase 3
- B2: rule graph models: ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine. — Phase 3
- B3: Alembic migration 0002_rule_graph.py → alembic/versions/0002_rule_graph.py (creates extraction_drafts, rule_versions, clause_nodes, addendum_nodes). — Phase 3 — Status: IMPLEMENTED (committed, pushed on branch person-b-extraction-rule-graph)

## Person C — Deterministic Engine

Phase ownership: Phase 4 — Engine & Reconciliation (all tasks below).

Status: DONE — Deliverables: 5/5 (C1, C2, C3, C4, C5).

- C1: money utilities: integer paise arithmetic helpers. — Phase 4
- C2: version resolution algorithm + addenda override precedence. — Phase 4
- C3: commission calculation from active clause version + addenda; sliding-scale loss ratio - formula TBD per open questions. — Phase 4
- C4: reconciliation engine: compare computed vs stated; emit ReconciliationResult with citations. — Phase 4
- C5: demo case test: 32.5% stated vs 30% required → $250,000 overcharge with clause citation. — Phase 4

## Person D — API, Exceptions, Query Drafts, Docs

Phase ownership: Phases 1, 5, and 6 for build tasks; D3 is cross-cutting documentation spanning those phases.

Status: DONE — Deliverables: 3/3 (D1, D2, D3). All 9 endpoints live; demo flow verified.

- D1: FastAPI app skeleton, settings, routing; endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts. — Phases 1 and 6 (D1a–D1c Phase 1; D1d–D1e Phase 6)
- D2: exception agent: on discrepancy create Exception and draft formal query to cedant. — Phase 5 (D2a–D2c); endpoint contracts feed Phase 6 (D1d)
- D3: create this doc set: README, ARCHITECTURE, IMPLEMENTATION_PLAN, TODOS, OPEN_QUESTIONS, ADRs. — Docs for Phases 1, 5, 6; final doc sync after Phase 6

## Person E — Frontend

Phase ownership: Phases 7, 8, and 9.

Status: DONE — Deliverables: 5/5 (E1, E2, E3, E4, E5).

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
- Verification: offline `alembic upgrade head --sql` passes; online PostgreSQL upgrade pending

### Phase 2 — Ingestion — Owner: Person A

- A1: Ingestion package (accept treaty files / EDGAR / statement JSON; store raw payload with checksum + metadata) → app/ingestion/*
- A2: Synthetic quarterly cedant statement fixtures → tests/fixtures/
- A3: Statement schema definition (minimal: premium_paise, loss_ratio_bps, commission_rate_bps, currency, line_items) → app/ingestion/schemas.py
- Verification: pytest — 81 passed, 1 POSIX-only skip (per IMPLEMENTATION_PLAN)

### Phase 3 — Extraction & Rule Graph — Owner: Person B

- B1: Extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas for clause/addendum/statement) → app/extraction/*
- B2: Rule graph models (ExtractionDraft lifecycle pending/approved/rejected, RuleVersion, ClauseNode, AddendumNode; approval state machine) → app/rules/*
- B3: Alembic migration 0002_rule_graph.py → alembic/versions/0002_rule_graph.py (merged via 0003_merge_rule_graph_and_exceptions.py)
- Status: IMPLEMENTED — B1–B3 complete; committed on branch person-b-extraction-rule-graph and merged via PR #3
- Verification: py_compile/import pass; pytest 127 passed; ruff reports pre-existing I001/UP017 diagnostics (non-blocking)

### Phase 4 — Engine & Reconciliation — Owner: Person C

- C1: Money utilities (integer paise arithmetic helpers) → app/engine/money.py
- C2: Version resolution algorithm + addenda override precedence → app/engine/resolution.py
- C3: Commission calculation from active clause version + addenda; sliding-scale loss ratio → app/engine/commission.py
- C4: Reconciliation engine (compare computed vs stated; emit ReconciliationResult with citations) → app/engine/reconcile.py
- C5: Demo case test (32.5% stated vs 30% required → $250,000 overcharge with clause citation) → tests/test_engine_commission.py, tests/test_engine_reconcile.py (demo case included)
- Verification: `python -m unittest discover -s tests` — 25/25 PASS incl. demo case; pytest 127 passed

### Phase 5 — Exceptions & Query Drafts — Owner: Person D

- D2a: Exception agent (on discrepancy, create Exception) → app/exceptions/service.py (`create_exception`)
- D2b: Query drafter (draft formal query to cedant per Exception) → app/exceptions/service.py (`create_or_get_query_draft`)
- D2c: API endpoints for /v1/exceptions and /v1/query-drafts → app/api/routes.py
- Verification: pytest — 127 passed, including the demo overcharge (25,000,000 paise / 250,000 INR)

### Phase 6 — API Integration & Demo — Owner: Person D

- D1: FastAPI app skeleton, settings, routing (reuse from Phase 1) → app/api/
- D1d: Endpoint contracts for all 9 endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts → app/api/routes.py
- D1e: Integration tests → tests/api/test_api.py, tests/api/test_rule_flow.py
- Verification: pytest — 174 passed, 2 skipped (PostgreSQL); 171 passed, 3 skipped (SQLite); demo flow run in the browser

### Phase 7 — Frontend scaffold — Owner: Person E

- E1a: Verify/adjust frontend/vite.config.ts with /v1 → http://localhost:8000 dev proxy
- E1b: Verify frontend/.env.example with VITE_API_BASE_URL=http://localhost:8000/v1
- E1c: Verify frontend/tsconfig.json, tsconfig.app.json, tsconfig.node.json
- E1d: Verify frontend/index.html
- Verification: `npm run build` — PASS

### Phase 8 — Frontend API client & data layer — Owner: Person E

- E2: API client & types → frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts
- E3: Data layer → frontend/src/lib/queryClient.ts, frontend/src/hooks/*
- Verification: `tsc --noEmit` — PASS

### Phase 9 — Frontend screens & components — Owner: Person E

- E4: Screens → frontend/src/pages/* (Dashboard, RuleManagement, ReconciliationResults, ExceptionsQueryDrafts, DemoPanel)
- E5: Components + format → frontend/src/components/*, frontend/src/lib/format.ts
- E4/E5 disjoint write sets — may run in parallel
- Verification: `oxlint` + `npm run build` — PASS

## End-to-End Phase Tracking

### Phase-by-Phase Status

| Phase | Name | Owner | Status | Completion | Key Files | Verification |
|---|---|---|---|---|---|---|
| 1 | Foundation & Schema | Person D | COMPLETE | 100% | pyproject.toml, app/config/settings.py, alembic.ini, alembic/versions/0001_initial_schema.py, alembic/env.py | Offline `alembic upgrade head --sql` passes; online PostgreSQL upgrade pending |
| 2 | Ingestion | Person A | DONE | 100% | app/ingestion/, tests/fixtures/statements/ | 81 passed, 1 POSIX-only skip (per IMPLEMENTATION_PLAN) |
| 3 | Extraction & Rule Graph | Person B | DONE | 100% | app/extraction/, app/rules/ | B1–B3 complete; multi-provider support added; committed on branch `person-b-extraction-rule-graph`, merged via PR #3; pytest 217 passed, 2 skipped |
| 4 | Engine & Reconciliation | Person C | DONE | 100% | app/engine/ | 25/25 `unittest` PASS incl. demo case |
| 5 | Exceptions & Query Drafts | Person D | DONE | 100% | app/exceptions/, alembic/versions/0002_exceptions_query_drafts.py | pytest 127 passed incl. demo overcharge (25,000,000 paise / 250,000 INR) |
| 6 | API Integration & Demo | Person D | DONE | 100% | app/api/, app/main.py, app/reconciliation/ | All 9 endpoints live; demo flow verified |
| 7 | Frontend scaffold | Person E | DONE | 100% | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/index.html, frontend/.env.example | `npm run build` PASS |
| 8 | Frontend API client & data layer | Person E | DONE | 100% | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/hooks/* | `tsc --noEmit` PASS |
| 9 | Frontend screens & components | Person E | DONE | 100% | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts | `oxlint` + `npm run build` PASS |

All nine phases are complete.

### Per-Person Summary

| Person | Phases Owned | Status | Deliverables Complete |
|---|---|---|---|
| Person A | Phase 2 | DONE | 3/3 (A1, A2, A3) |
| Person B | Phase 3 | IMPLEMENTED | 3/3 (B1, B2, B3) |
| Person C | Phase 4 | DONE | 5/5 (C1, C2, C3, C4, C5) |
| Person D | Phases 1, 5, 6 | DONE | 3/3 (D1, D2, D3) |
| Person E | Phases 7, 8, 9 | DONE | 5/5 (E1, E2, E3, E4, E5) |

### Completed (branch `feat/complete-outstanding-tasks`, PR #10)

Verified 2026-12-26: backend 174 passed, 2 skipped (PostgreSQL); 171 passed, 3 skipped (SQLite); ruff and mypy clean; frontend tests, lint and build pass.

- [x] Extraction drafts, approval/rejection and rule version activation are stored in the database (previously placeholders).
- [x] Reconciliation runs on the stored statement and active rules, and its results are stored (previously hardcoded).
- [x] Migration `0004` adds reconciliation results and widens money columns to 64-bit.
- [x] Frontend audit findings, engine test gaps and the type error are fixed.
- [x] The Docker backend applies migrations on startup.

### Errors found in testing and fixed

- [x] A non-object `additive_fields` could be approved and then made every reconciliation for that contract fail with 500. Now rejected with 422 when the draft is created.
- [x] Parallel approvals gave different rule versions the same version number. Numbering is now locked per contract on PostgreSQL.
- [x] An out-of-range `version` or `source_order` returned 500. Now 422.
- [x] Simultaneous identical submissions returned 500. They now return the stored record.
- [x] `POST /v1/exceptions` accepted any amounts and reconciliation ID. Both are now checked against the stored result.

### Open tasks and decisions

- [x] ADR-002 and ADR-003 accepted (2026-12-25); implementation follows the approved behavior.
- [x] Raising the same discrepancy again returns the existing exception.
- [x] Frontend component tests added (static rendering; screens and clicks are not covered).
- [x] `start.sh`, `start.ps1` and the browser flow run on 2026-12-26.
- [x] Services reconnected (they had been switched back to `501` stubs).
- [x] Migrations now use the same database as the app; without `DATABASE_URL` they used a different SQLite file.

### LLM configuration / deployment step
- [ ] **LLM provider configuration for live extraction:** configure `LLM_PROVIDER` (openai|gemini|anthropic|kilo, default openai) plus the matching provider API key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `KILO_API_KEY`) in the backend environment / `.env` before the LLM-powered extraction path can run; `POST /v1/rules/extractions` currently wires only the pre-validated payload path (`create_extraction_draft`).

### Decisions needed from the project owner (as of 2026-12-26)

- [ ] **Sliding-scale commission:** what are the loss-ratio bands and rates? Until approved, such clauses reconcile as `unable_to_determine` (`docs/OPEN_QUESTIONS.md`).
- [ ] **Other clause codes:** which codes besides `COMM-SLIDING-01` should be checked for commission?
- [ ] **Deactivating a rule version:** is it wanted? It would add a tenth endpoint, and ADR-006 allows nine.
- [ ] **Version-numbering lock:** confirm the per-contract lock (concurrency control is still an open question).
- [ ] **Who approves drafts:** confirm that an analyst, not only an admin, may approve.
- [ ] **`needs_review` rule:** confirm it is refused for passed results, and that an amount the engine could not compute is accepted as entered.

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


## Deferred (2026-12-25 audit)

All items are closed: services reconnected, `App.css` removed, engine test gaps covered and frontend tests added.
