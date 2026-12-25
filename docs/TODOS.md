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

- C1: money utilities: integer paise arithmetic helpers.
- C2: version resolution algorithm + addenda override precedence.
- C3: commission calculation from active clause version + addenda; sliding-scale loss ratio - formula TBD per open questions.
- C4: reconciliation engine: compare computed vs stated; emit ReconciliationResult with citations.
- C5: demo case test: 32.5% stated vs 30% required → $250,000 overcharge with clause citation.

## Person D — API, Exceptions, Query Drafts, Docs

- D1: FastAPI app skeleton, settings, routing; endpoints: POST /v1/treaties, POST /v1/statements, POST /v1/rules/extractions, POST /v1/rules/approvals/{extraction_id}, POST /v1/rule-versions/{version_id}/activate, POST /v1/reconcile, GET /v1/reconcile/{reconciliation_id}, POST /v1/exceptions, POST /v1/query-drafts.
- D2: exception agent: on discrepancy create Exception and draft formal query to cedant.
- D3: create this doc set: README, ARCHITECTURE, IMPLEMENTATION_PLAN, TODOS, OPEN_QUESTIONS, ADRs.

## Person E — Frontend

- [x] E1: Frontend scaffold (files: frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/tsconfig.app.json, frontend/index.html, frontend/.env.example; installed `react-router` and `@tanstack/react-query`; verified `/v1` proxy, `"strict": true`, and `npm run build`).
- [x] E2: API client & types (files: frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts; aligned with accepted ADR-006 error envelope, `application/octet-stream` treaty upload, strict Person A `StatementDocument`, in-memory Bearer token, and `501` handling; verified `tsc --noEmit` clean).
- [x] E3: Data layer (files: frontend/src/lib/queryClient.ts, frontend/src/lib/workspaceContext.ts, frontend/src/lib/workspaceStore.tsx, frontend/src/lib/demoFixture.ts, frontend/src/hooks/useTreatyLedger.ts, frontend/src/hooks/useTheme.ts, frontend/src/hooks/index.ts; stale-while-revalidate enabled; demo fixture matches Person A `demo_overcharge.json`).
- [x] E4: Screens (files: frontend/src/pages/Dashboard.tsx, frontend/src/pages/RuleManagement.tsx, frontend/src/pages/ReconciliationResults.tsx, frontend/src/pages/ExceptionsQueryDrafts.tsx, frontend/src/pages/DemoPanel.tsx, frontend/src/pages/index.ts, frontend/src/App.tsx, frontend/src/main.tsx; includes in-memory Bearer token modal; verified `npm run build` and `oxlint`).
- [x] E5: Components + format + theming (files: frontend/src/components/*, frontend/src/lib/format.ts, frontend/src/styles/tokens.css, frontend/src/styles/themes.css, frontend/src/styles/components.css, frontend/src/index.css; ADR-006 `Citation` & `ErrorState` updated; pure integer/BigInt paise and bps arithmetic verified via assertions).
