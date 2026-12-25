# Open Questions

### Exact clause/addendum schema and precedence rules (base vs amendment clause kinds; addenda override semantics; tie-break rules)
Open — pending final approval (see ADR-002).

### Statement schema and line-item semantics (which line items map to premium, loss, commission; currency and units)
Resolved (MVP) — approved by project owner on 2026-12-25. Statement JSON: `statement_ref`, `contract_code`, `period_start`, `period_end`, `currency = "INR"`, `cedant_ref` (non-PII code), `lines: [{line_type: "premium|loss|commission", amount_paise: int, rate_bps: int | null, description: str | null}]`. Floats, unknown `line_type`, and missing required fields are rejected. See ADR-004.

### SEC EDGAR access (rate limits, authentication, which filings to ingest)
Resolved (MVP scope) — approved 2026-12-25: reference-only ingestion (accession/filing metadata + SHA-256 checksum), zero external network calls. Live EDGAR retrieval remains deferred.

### LLM provider and prompt design (MVP: provider-agnostic client)
Open — pending final approval (see ADR-001).

### Auth model (roles analyst/admin for the endpoint permission assumptions)
Partially resolved — approved 2026-12-25: no auth implementation in Phase 2; endpoints designed to deny by default when auth middleware is added in Phase 6. Analyst/admin roles remain Open.

### Concurrency control for rule version activation (row locking where invariant needs)
Open — pending final approval.

### Data retention and audit requirements
Partially resolved (MVP storage baseline) — approved 2026-12-25: private non-public local storage in a configurable directory with 0600 permissions, SHA-256 checksums, no deletion endpoint yet, no document content in logs/errors/audit. Full retention and deletion policy remains Open.

### Sliding-scale commission formula details (loss ratio thresholds/bands)
Open — pending final approval.

### Query draft wording requirements (legal sufficiency)
Open — pending final approval.

### List endpoints beyond the 9 documented
Open — pending final approval.

### Request/response field names beyond the entity sketch
Partially resolved for A1 (`POST /v1/treaties`, `POST /v1/statements`) — approved 2026-12-25; remaining endpoints Open.

### Error response codes for all endpoints
Partially resolved for A1 (`400`, `409`, `413`, `415`, `422`) — approved 2026-12-25; remaining endpoints Open.

### Money display units
Resolved — approved 2026-12-25 (ADR-004 Accepted): integer paise (INR) internally and at ingest; decimal display units only at presentation boundaries.

### ADR-001 vs frontend stack conflict (resolved by ADR-005)
Resolved — ADR-001 defines the backend stack (Accepted); ADR-005 defines the frontend stack.

### Missing design system docs (docs/design/DESIGN_SYSTEM.md, docs/design/SAAS_UI_POLICY.md, docs/design/pages/, client/src)
Open — pending final approval.

### Demo fixture location and whether demo mode requires auth
Partially resolved — fixture location approved 2026-12-25: `backend/tests/fixtures/statements/` (importable for demo/tests). Whether demo mode requires auth remains Open.

### Cedant reference semantics (is it PII?)
Resolved (MVP) — approved 2026-12-25: `cedant_ref` must be a non-PII code; no personal information collected or stored.
