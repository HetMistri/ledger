# Open Questions

### Exact clause/addendum schema and precedence rules (base vs amendment clause kinds; addenda override semantics; tie-break rules)
Open — pending final approval (see ADR-002).

### Statement schema and line-item semantics (which line items map to premium, loss, commission; currency and units)
Resolved (MVP) — approved by project owner on 2026-12-25. Statement JSON: `statement_ref`, `contract_code`, `period_start`, `period_end`, `currency = "INR"`, `cedant_ref` (non-PII code), `lines: [{line_type: "premium|loss|commission", amount_paise: int, rate_bps: int | null, description: str | null}]`. Floats, unknown `line_type`, and missing required fields are rejected. See ADR-004.

### SEC EDGAR access (rate limits, authentication, which filings to ingest)
Resolved (MVP scope) — approved 2026-12-25: reference-only ingestion (accession/filing metadata + SHA-256 checksum), zero external network calls. Live EDGAR retrieval remains deferred.

### LLM provider and prompt design (MVP: provider-agnostic client)
Resolved — provider-agnostic interface. The LLM client accepts any provider via configuration (provider, API key, base URL, model) at runtime; not locked to a single vendor. Prompt templates defined per extraction type (clause, addendum, statement).

### Auth model (roles analyst/admin for the endpoint permission assumptions)
Resolved (MVP) — approved 2026-12-25 (ADR-006 Accepted): `TL_AUTH_MODE=local|bearer`; single `AuthContext` dependency; static `analyst`/`admin` tokens compared with `hmac.compare_digest`; deny-by-default `401`/`403` in bearer mode; non-PII `actor_id`; `/` and `/health` unauthenticated. Real user identity / SSO / PII-bearing auth remains Open.

### Concurrency control for rule version activation (row locking where invariant needs)
Open — pending final approval.

### Data retention and audit requirements
Partially resolved (MVP storage baseline) — approved 2026-12-25: private non-public local storage in a configurable directory with 0600 permissions, SHA-256 checksums, no deletion endpoint yet, no document content in logs/errors/audit. Full retention and deletion policy remains Open.

### Sliding-scale commission formula details (loss ratio thresholds/bands)
Open — pending final approval.

### Query draft wording requirements (legal sufficiency)
Partially resolved — approved 2026-12-25 (ADR-006 Accepted): deterministic template wording with integer paise-to-INR formatting (no LLM, no external delivery; demo overcharge 25,000,000 paise / 250,000 INR). Legal sufficiency of the template remains Open.

### List endpoints beyond the 9 documented
Resolved (MVP) — approved 2026-12-25 (ADR-006 Accepted): deferred; D1 MVP exposes strictly the 9 documented `/v1/*` endpoints.

### Request/response field names beyond the entity sketch
Resolved (MVP) — approved 2026-12-25 (ADR-006 Accepted): strict snake_case Pydantic v2 schemas in `backend/app/api/schemas.py` and `backend/app/exceptions/schemas.py`, integer paise INR only, reusing Person A's statement/EDGAR schemas.

### Error response codes for all endpoints
Resolved (MVP) — approved 2026-12-25 (ADR-006 Accepted): `{"error": {"code", "message", "details"}}` with `400/401/403/404/409/413/415/422/501/500`; sanitized messages, no payload or PII echoed.

### Money display units
Resolved — approved 2026-12-25 (ADR-004 Accepted): integer paise (INR) internally and at ingest; decimal display units only at presentation boundaries.

### ADR-001 vs frontend stack conflict (resolved by ADR-005)
Resolved — ADR-001 defines the backend stack (Accepted); ADR-005 defines the frontend stack.

### Missing design system docs (docs/design/DESIGN_SYSTEM.md, docs/design/SAAS_UI_POLICY.md, docs/design/pages/, client/src)
Open — pending final approval.

### Demo fixture location and whether demo mode requires auth
Resolved (MVP) — fixture location approved 2026-12-25: `backend/tests/fixtures/statements/` (importable for demo/tests); `TL_AUTH_MODE=local` (default) is the unauthenticated local demo mode, `bearer` denies by default (ADR-006 Accepted).

### Cedant reference semantics (is it PII?)
Resolved (MVP) — approved 2026-12-25: `cedant_ref` must be a non-PII code; no personal information collected or stored.

---

### Current phase status and follow-ups
Implemented (verified 2026-12-25) — Phase 1 complete; Phases 2–5 complete; Phase 6 partial (the API exposes 9 endpoints; five B/C-dependent endpoints return `501 service_not_available`); Phases 7–9 complete. Phase 1 completed with the deferred/coverage follow-ups below.

### Deferred full async migration for `app/extraction/service.py` and `app/rules/service.py`
Open — deferred. Current status: both services are typed against `AsyncSession` (`sqlalchemy.ext.asyncio`), while the sync `get_session()` in `app/db/session.py` is not wired to them. Unresolved: whether these services and their call sites will be migrated to async end-to-end or switched to sync sessions. Requires approval/planning because it changes session and transaction boundaries plus test setup. Status: not wired, deferred.

### Functional test coverage gap for `app.rules.models`
Open. Current status: no functional test imports `app.rules.models`, so model-level behavior is not covered by `pytest`. Recommended: add a smoke test or API coverage that imports/creates the rule graph with synthetic fixtures. Not required to unblock the D1 API, but should be closed before rule-graph work is treated as verified.

### Pre-existing lint issue: `I001` import order in `app/rules/models.py`
Open — optional cleanup. Current status: `ruff check app/rules/models.py` reports one fixable `I001` import-order diagnostic (import ordering in the `sqlalchemy` block and `uuid` placement). It is pre-existing and non-blocking; clean up separately only if approved, not bundled with unrelated changes.

### Missing foreign key on `extraction_drafts.source_document_id` to `raw_documents.id`
Open. Current status: no FK constraint is declared. `extraction_drafts.source_document_id` is `UUID(as_uuid=True)` while `raw_documents.id` is `String(36)`, so adding the FK requires an approved migration that aligns the two types first (for example, converting the referenced column to UUID or the referencing column to String(36)). Related: `statements.raw_document_id` already uses `String(36)` -> `raw_documents.id` correctly.

### Recent audit findings (Person C / Person E) — 2026-12-25

Audit result: APPROVED (0 BLOCKER, 0 MAJOR; 5 MINOR, 2 NIT).
Person C (Phase 4): all 5 tasks complete; engine tests 25/25 pass; demo case verified.
Person E (Phases 7–9): all tasks present and verified (tsc, oxlint, build pass).

- E2-001: `frontend/src/lib/format.ts` — `parseRupeesToPaise` accepts malformed comma placement; should reject.
- E2-002: `frontend/src/types/api.ts` — missing `max_length=36` constraints on some ID fields; compare backend schemas.
- E3-001: `frontend/src/lib/demoFixture.ts` — query-draft wording and discrepancy summary do not match backend deterministic generation (`backend/app/exceptions/service.py`, `backend/app/engine/reconcile.py`).
- E4-001: `frontend/src/pages/ReconciliationResults.tsx` — discrepancy banner status derived only from commission difference, not actual discrepancy kind.
- E4-002: `frontend/src/pages/RuleManagement.tsx` — activation-by-ID form fabricates a placeholder `RuleVersionRead`.
- E5-001: `frontend/src/lib/format.ts` — `formatPaise` docstring example does not match actual output.
- E5-002: `frontend/src/App.css` — unused file; remove or wire.
- Backend engine test gaps (minor, non-blocking): addenda effective-window exclusion tests; invalid window on non-matching records; zero-premium with loss > 0; rate > 10000 rejection test; missing clause path; non-integer paise inputs; `stated_premium_paise` / `stated_loss_paise` overrides.
- Frontend has no automated tests (build/lint pass only).
