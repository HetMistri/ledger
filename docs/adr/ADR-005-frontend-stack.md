# ADR-005: Frontend Stack

## Status

Accepted — 2026-12-25

## Context

TreatyLedger's backend surface is already decided in ADR-001 (Python 3.12, FastAPI, PostgreSQL, SQLAlchemy 2.x + Alembic, provider-agnostic structured-output LLM client). The system also needs a web frontend that ingests treaty and statement data, surfaces extraction drafts behind the human approval gate (ADR-003), renders reconciliation results with computed vs stated values and citations, and shows exceptions and query drafts. Off-the-shelf LLMs fail when asked to audit statements; the frontend must not duplicate business rules. ADR-001 vs frontend stack: ADR-001 selects the backend; this ADR selects the frontend; the two are independent surfaces.

## Decision

Recommended — pending final approval. Chosen frontend stack:

- React 19 + Vite + TypeScript (strict)
- React Router for navigation
- TanStack Query for data fetching, with stale-while-revalidate
- Theming via three-layer CSS custom properties (light/dark via data-theme on <html>)
- Hand-rolled presentational primitives (StatusBadge, MoneyAmount, PercentText, CitationList, LoadingState, ErrorState, EmptyState, Button, Input, Card, Badge, Table/List, Toast, Modal, Skeleton)
- Thin fetch wrapper (no axios)
- Vite dev proxy '/v1' → backend; production via backend CORS or same-origin

## Consequences

- React 19 + Vite + TypeScript (strict) provides a fast dev loop and static type checking.
- React Router gives declarative navigation for the planned screens (Dashboard, Rule Management, Reconciliation Results, Exceptions & Query Drafts, Demo mode).
- TanStack Query provides caching, stale-while-revalidate (previous data is kept when a refetch fails), retries, and loading/error state handling.
- Three-layer CSS custom properties (primitive → semantic → component) with light/dark via data-theme on <html> support theming without a framework.
- Hand-rolled presentational primitives match the planned component set without adding an undecided component library dependency.
- A thin fetch wrapper centralizes base URL resolution (VITE_API_BASE_URL; default same-origin) and avoids axios.
- Money handling follows ADR-004: integer paise only; paise → display conversion happens only at the presentation boundary.
- The frontend never hides data as the control; permission states (sign-in gate / access denied) are handled by the backend.

## Alternatives

| Approach | Latency | Complexity | Maintainability | Migration Risk | Verdict |
| --- | --- | --- | --- | --- | --- |
| Next.js | Low | Medium | Medium | Medium | ❌ Rejected |
| SWR | Low | Medium | Medium | Medium | ❌ Rejected |
| Vue | Low | Medium | Medium | Medium | ❌ Rejected |
| Plain fetch + useState | Low | High | Low | Low | ❌ Rejected |
| Redux | Low | High | Low | Medium | ❌ Rejected |


## Deviation note (2026-12-25 audit)

Frontend stack is recommended-but-implemented: React 19 + Vite + TypeScript SPA exists in `frontend/` and builds pass, but ADR status reflects recommended-not-approved; treat as implemented pending formal approval.
