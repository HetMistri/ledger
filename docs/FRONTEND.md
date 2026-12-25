# Frontend Integration Plan (TreatyLedger)

## Purpose & Scope

TreatyLedger's frontend is the client that ingests treaty and statement data, surfaces extraction drafts behind the human approval gate, renders reconciliation results with computed vs stated values and citations, and shows exceptions and query drafts. This document is the frontend integration plan: it covers the recommended frontend stack, the planned frontend layout, the backend integration contract, the screens and UI/UX, the interaction contracts, the task distribution, and the open items.

Invariants (binding for all frontend work):

- Money is integer paise (INR) (see ADR-004). The frontend performs integer math only and converts paise to display units only at the presentation boundary.
- No PII is collected, displayed, or exposed by the frontend.
- No repo facts are assumed beyond the planning documents; file paths below reflect actual existing files where the Vite scaffold exists, and planned structure elsewhere.

All technology and layout choices below are recommendations; final approval is still required.

## Recommended Frontend Stack

| Choice | Recommendation | Rationale |
| --- | --- | --- |
| Build tool / bundler | Recommended — pending final approval: Vite | Fast dev server, fast HMR, plugin ecosystem, and simple dev-proxy configuration for the '/v1' → backend dev proxy. |
| Language | Recommended — pending final approval: TypeScript (strict) | Static typing catches contract mismatches early; strict mode is enforced. |
| UI framework | Recommended — pending final approval: React 19 | Component model with hooks; mature ecosystem; matches the planned component set. |
| Navigation | Recommended — pending final approval: React Router | Declarative routing for the planned screens (Dashboard, Rule Management, Reconciliation Results, Exceptions & Query Drafts, Demo mode). |
| Data fetching and caching | Recommended — pending final approval: TanStack Query | Caching, stale-while-revalidate, retries, and loading/error state handling for the documented endpoints. |
| Theming | Recommended — pending final approval: three-layer CSS custom properties (light/dark via data-theme on <html>) | Layered tokens (primitive → semantic → component) allow light/dark switching with a single attribute on <html>. |
| HTTP client | Recommended — pending final approval: thin fetch wrapper (no axios) | fetch is built into the platform; a thin wrapper centralizes base URL resolution, headers, and error handling. |
| Presentational primitives | Recommended — pending final approval: hand-rolled primitives (Button, Input, Card, Badge, Table/List, Toast, Modal, Skeleton, EmptyState) | Small set matches the planned screens; avoids pulling in a component library that has not been decided. |
| Money handling | Recommended — pending final approval: integer paise only; paise → display conversion only at the presentation boundary | Follows ADR-004; no floating-point arithmetic in the frontend data path. |

## Frontend Layout & Module Decomposition

Note: files marked EXISTS are Vite-created; files marked PLANNED are to be implemented.

| Path | Responsibility |
| --- | --- |
| frontend/ | Frontend root: package.json, vite.config.ts, tsconfig.json, index.html, .env.example |
| frontend/package.json | EXISTS (scripts dev/build/lint/preview; deps react/react-dom/react-router/@tanstack/react-query; devDeps vite typescript @vitejs/plugin-react oxlint @types/*) |
| frontend/vite.config.ts | EXISTS (Vite config with /v1 → http://localhost:8000 dev proxy) |
| frontend/tsconfig.json | EXISTS (Vite-created; references tsconfig.app.json and tsconfig.node.json) |
| frontend/tsconfig.app.json | EXISTS (`strict: true` enabled) |
| frontend/tsconfig.node.json | EXISTS |
| frontend/index.html | EXISTS (title `TreatyLedger`; div#root; script /src/main.tsx) |
| frontend/.env.example | EXISTS (VITE_API_BASE_URL=http://localhost:8000/v1) |
| frontend/src/main.tsx | EXISTS (React entry point; QueryClientProvider, WorkspaceProvider, ToastProvider, BrowserRouter) |
| frontend/src/App.tsx | EXISTS (root shell layout; React Router routes; theme toggle; skip link) |
| frontend/src/index.css | EXISTS (imports three-layer CSS stylesheets) |
| frontend/src/App.css | EXISTS (unused Vite starter stylesheet) |
| frontend/public/ | EXISTS (favicon.svg, icons.svg) |
| frontend/src/assets/ | EXISTS (vite.svg, react.svg, hero.png) |
| frontend/src/styles/ | EXISTS (three-layer CSS custom properties: tokens.css, themes.css, components.css) |
| frontend/src/types/api.ts | EXISTS (shared TypeScript types for integer paise/bps API payloads; no PII) |
| frontend/src/api/client.ts | EXISTS (thin fetch wrapper; base URL from VITE_API_BASE_URL; prevents duplicate `/v1/v1`) |
| frontend/src/api/endpoints.ts | EXISTS (endpoint map for the 9 documented endpoints) |
| frontend/src/lib/queryClient.ts | EXISTS (TanStack Query client with stale-while-revalidate) |
| frontend/src/lib/format.ts | EXISTS (pure integer/BigInt paise and bps parsing/formatting at presentation boundary) |
| frontend/src/lib/demoFixture.ts | EXISTS (synthetic demo fixture for 32.50% vs 30.00% commission overcharge case) |
| frontend/src/lib/workspaceContext.ts | EXISTS (session workspace context type & hook) |
| frontend/src/lib/workspaceStore.tsx | EXISTS (session-scoped store for mutation results & demo state; avoids undocumented GET list calls) |
| frontend/src/hooks/ | EXISTS (useTreatyLedger.ts, useTheme.ts, index.ts) |
| frontend/src/pages/ | EXISTS (Dashboard.tsx, RuleManagement.tsx, ReconciliationResults.tsx, ExceptionsQueryDrafts.tsx, DemoPanel.tsx, index.ts) |
| frontend/src/pages/Dashboard | EXISTS (treaty form, statement form, session metrics & recent lists) |
| frontend/src/pages/RuleManagement | EXISTS (extraction draft creation, terminal approve/reject modals, rule version list, gated activation confirm modal) |
| frontend/src/pages/ReconciliationResults | EXISTS (run reconciliation, GET by ID lookup, computed vs stated table, discrepancy banner, expandable citations) |
| frontend/src/pages/ExceptionsQueryDrafts | EXISTS (exception form & list, query draft creation, formatted draft wording with copy & citations) |
| frontend/src/pages/DemoPanel | EXISTS (loads synthetic demo statement; 32.50% vs 30.00% commission; 250,000 INR / 25,000,000 paise overcharge; citations; live API trigger) |
| frontend/src/components/ | EXISTS (Badge, StatusBadge, MoneyAmount, MoneyDifference, PercentText, CitationList, LoadingState, ErrorState, EmptyState, Button, Input, Select, Textarea, Card, Table, Toast, toastContext, Modal, Skeleton, index) |

## Backend Integration Contract

Base URL config:

- The API base URL is configured via `VITE_API_BASE_URL`. When unset, the frontend defaults to same-origin.
- Development: Vite dev proxy '/v1' → backend.
- Production: the frontend calls the backend via same-origin or via backend CORS configuration.

Endpoint map (9 documented endpoints):

| Method | Path | Purpose |
| --- | --- | --- |
| POST | /v1/treaties | Create/register a treaty |
| POST | /v1/statements | Ingest a statement |
| POST | /v1/rules/extractions | Create extraction drafts from an LLM extraction |
| POST | /v1/rules/approvals/{extraction_id} | Approve or reject an extraction draft |
| POST | /v1/rule-versions/{version_id}/activate | Explicitly activate a rule version |
| POST | /v1/reconcile | Run reconciliation of computed values against a statement |
| GET | /v1/reconcile/{reconciliation_id} | Fetch a reconciliation result |
| POST | /v1/exceptions | Create an exception (e.g., on discrepancy) |
| POST | /v1/query-drafts | Create a query draft for an exception |

Note: the endpoint map above covers the 9 documented endpoints. List endpoints beyond the 9 documented are unresolved (see Unresolved).

## Screens & UI/UX

- Dashboard (ingest): treaty form, statement form, recent lists.
- Rule Management: extraction draft list; approve/reject when status is pending; rule version list; activation is gated on all contained extraction drafts being approved; activation uses an explicit confirm modal.
- Reconciliation Results: list; detail shows computed vs stated premium/loss/commission with difference highlight (positive = overcharge, negative = under-accrual, zero = match); discrepancy banner; citations expandable.
- Exceptions & Query Drafts: list; detail shows the query draft wording.
- Demo mode: load the synthetic demo statement; stated 32.5% commission on premium 10,000,000 vs computed 30%; overcharge 250,000; discrepancy flag; exact overriding clause/addendum citation.

## Interaction Contracts

- List states: loading, empty, partial, and error states are handled for lists and query results.
- Stale-while-revalidate: previous data is kept when a refetch fails.
- Draft transitions: pending → approved/rejected; these are terminal states.
- Version activation is gated on all contained extraction drafts being approved (see ADR-003); activation is an explicit operation with an explicit confirm modal.
- Toasts for success, error, and info notifications.
- Inline field errors for form validation.
- Empty states are shown for lists with no items.
- Permission states: sign-in gate / access denied. The backend is the control; the frontend never hides data as the control.

## Accessibility Summary

- Use semantic HTML elements for structure and screen-reader semantics (Recommended — pending final approval).
- All interactive elements are keyboard reachable and operable; modals trap focus and restore focus on close (Recommended — pending final approval).
- Icon-only controls have accessible names (Recommended — pending final approval).
- Color is never the only signal for differences; the difference highlight also uses text such as overcharge, under-accrual, or match (Recommended — pending final approval).
- Maintain sufficient contrast per the design tokens (Recommended — pending final approval).
- Respect reduced-motion preferences for animations (Recommended — pending final approval).
- Forms use labels and inline field errors announced accessibly (Recommended — pending final approval).

## Task Distribution (Person E tasks E1-E5 with file lists)

- E1 — Scaffold: DONE (frontend/package.json, vite.config.ts, tsconfig.json, tsconfig.app.json, index.html, .env.example; verified `npm run build`).
- E2 — API client & types: DONE (src/api/client.ts, src/api/endpoints.ts, src/types/api.ts; verified `tsc --noEmit`).
- E3 — Data layer: DONE (src/lib/queryClient.ts, src/lib/workspaceContext.ts, src/lib/workspaceStore.tsx, src/lib/demoFixture.ts, src/hooks/*; verified `tsc --noEmit`).
- E4 — Screens: DONE (src/pages/*: Dashboard, RuleManagement, ReconciliationResults, ExceptionsQueryDrafts, DemoPanel; verified `npm run build` and `oxlint`).
- E5 — Components + format + theming: DONE (src/components/*, src/lib/format.ts, src/styles/*; verified integer paise/bps assertions and `npm run build`).
- E4 and E5 have disjoint write sets and may be parallel.

Verification status (aligned with accepted ADR-006 on `origin/feat/person-d-api-exceptions` and Person A `StatementDocument` / `demo_overcharge.json` on `origin/feat/person-a-ingestion`):

- `tsc -p tsconfig.app.json --noEmit` — PASS (0 errors)
- `oxlint` (`npm run lint`) — PASS (0 warnings, 0 errors across 36 files)
- `tsc -b && vite build` (`npm run build`) — PASS
- Integer paise/bps formatting & ADR-006 client error-envelope assertions — PASS
- Live end-to-end calls against running FastAPI server await merging A/D into one branch (Person B/C ports return HTTP `501` until wired).

## Non-Goals

- Frontend-only scope; no backend, database, migrations, or infra changes.
- No changes to auth, pricing, ML behavior, or business rules without approval.
- No PII handling beyond the no-PII invariant.
- No commit/push/deploy (agent rules).

## Unresolved

- List endpoints beyond the 9 documented.
- Request/response field names beyond the entity sketch (docs/ARCHITECTURE.md data model sketch).
- Error response codes.
- Money display units (beyond integer paise and presentation-boundary conversion).
- ADR-001 vs frontend stack conflict (resolved by ADR-005).
- Missing design system docs.
- Demo fixture location.
- Cedant reference semantics.

These items are also recorded in docs/OPEN_QUESTIONS.md.
