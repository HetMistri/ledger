# Implementation Plan

## Overview

Phased plan. Phases are sequential due to data dependencies: ingestion before extraction; rule graph before engine; engine before reconciliation and exceptions; API integration last. C needs B; D needs A, B, C; E (frontend) needs D (backend API); E4 (pages) and E5 (components) have disjoint write sets and may be parallel; docs last. File paths below reflect actual existing files where the scaffold exists, and planned structure elsewhere.

## Phase Plan

| Phase | Scope | Owner person(s) | Files | Dependencies | Verification |
| --- | --- | --- | --- | --- | --- |
| Phase 1 — Foundation & Schema | Project scaffolding: pyproject.toml, app/config/settings.py, initial Alembic schema | Person D | pyproject.toml, app/config/settings.py, alembic/versions/0001_initial_schema.py | — | uv run alembic upgrade head |
| Phase 2 — Ingestion | accept treaty files / EDGAR references / statement JSON; store raw payload with checksum and metadata | Person A | app/ingestion/* | Phase 1 | pytest |
| Phase 3 — Extraction & Rule Graph | extraction package (prompt templates, provider-agnostic LLM client, Pydantic output schemas) and rule graph models (ExtractionDraft lifecycle, RuleVersion, ClauseNode, AddendumNode) | Person B | app/extraction/*, app/rules/* | Phase 1 | pytest |
| Phase 4 — Engine & Reconciliation | money utilities, version resolution + addenda precedence, commission calculation, reconciliation engine, demo case test | Person C | app/engine/* | Phase 1, Phase 3 | pytest (incl. demo case) |
| Phase 5 — Exceptions & Query Drafts | exception agent: on discrepancy create Exception and draft formal query to cedant | Person D | app/exceptions/* | Phase 1, Phase 4 | pytest |
| Phase 6 — API Integration & Demo | FastAPI app skeleton, settings, routing; endpoints for treaties, statements, extractions, approvals, activation, reconciliation, exceptions, query drafts | Person D | app/api/* | Phase 1, Phase 2, Phase 3, Phase 4, Phase 5 | integration tests + demo run |
| Phase 7 — Frontend scaffold | Scaffold React frontend: package.json, vite.config.ts, tsconfig.json, tsconfig.app.json, index.html, .env.example (verified /v1 proxy, `strict: true`, router & query deps) | Person E | frontend/package.json, frontend/vite.config.ts, frontend/tsconfig.json, frontend/tsconfig.app.json, frontend/index.html, frontend/.env.example | Phase 6 | DONE (`npm run build` PASS) |
| Phase 8 — Frontend API client & data layer | API client, endpoints, types, query client, session store, demo fixture, hooks | Person E | frontend/src/api/client.ts, frontend/src/api/endpoints.ts, frontend/src/types/api.ts, frontend/src/lib/queryClient.ts, frontend/src/lib/workspaceContext.ts, frontend/src/lib/workspaceStore.tsx, frontend/src/lib/demoFixture.ts, frontend/src/hooks/* | Phase 7 | DONE (`tsc --noEmit` PASS) |
| Phase 9 — Frontend screens & components | Screens, components, integer paise/bps formatting, three-layer CSS theming | Person E | frontend/src/pages/*, frontend/src/components/*, frontend/src/lib/format.ts, frontend/src/styles/* | Phase 8 | DONE (`npm run lint` & `npm run build` PASS) |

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

Files: app/engine/*.
Owner: Person C.
Verify: pytest (incl. demo case).

### Phase 5 — Exceptions & Query Drafts

Files: app/exceptions/*.
Owner: Person D.
Verify: pytest.

### Phase 6 — API Integration & Demo

Files: app/api/*.
Owner: Person D.
Verify: integration tests + demo run.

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
