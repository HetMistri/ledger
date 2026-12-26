# Open Questions

### Exact clause/addendum schema and precedence rules (base vs amendment clause kinds; addenda override semantics; tie-break rules)
Open — pending final approval (see ADR-002).

### Statement schema and line-item semantics (which line items map to premium, loss, commission; currency and units)
Resolved (MVP) — approved by project owner on 2026-12-25. Statement JSON: `statement_ref`, `contract_code`, `period_start`, `period_end`, `currency = "INR"`, `cedant_ref` (non-PII code), `lines: [{line_type: "premium|loss|commission", amount_paise: int, rate_bps: int | null, description: str | null}]`. Floats, unknown `line_type`, and missing required fields are rejected. See ADR-004.

### SEC EDGAR access (rate limits, authentication, which filings to ingest)
Resolved (MVP scope) — approved 2026-12-25: reference-only ingestion (accession/filing metadata + SHA-256 checksum), zero external network calls. Live EDGAR retrieval remains deferred.

### LLM provider and prompt design (MVP: provider-agnostic client)
Resolved — provider-agnostic interface. The LLM client accepts any provider via configuration (provider, API key, base URL, model) at runtime; not locked to a single vendor. Prompt templates defined per extraction type (clause, addendum, statement).

### LLM provider configuration requirement for live extraction
Open — the LLM-powered extraction path `create_extraction_draft_from_document` requires `LLM_PROVIDER` (openai|gemini|anthropic|kilo, default openai) plus the matching provider API key (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`, `KILO_API_KEY`) to be configured before live extraction can run. The `POST /v1/rules/extractions` endpoint currently wires only the pre-validated payload path (`create_extraction_draft`); wiring the LLM-powered path into an endpoint is pending. Extraction tests pass with a mocked `LLMClient` against no live provider.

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
Implemented — Phases 1–9 complete; all 9 endpoints live.

### Async vs sync database sessions
Resolved — extraction and rules services now use the synchronous `Session`, matching the rest of the backend.

### Type of `extraction_drafts.source_document_id`
Resolved — migration `0004_reconciliation_results` changes it to `String(36)` and adds the foreign key to `raw_documents.id`.

### Activation precondition scope
Needs confirmation — activation now checks the drafts contained in the rule version (one per version), as ADR-003 words it, instead of every draft on the contract.

### Audit findings (Person C / Person E)

Resolved — E2-001 to E5-002 fixed and the listed engine test gaps covered.


### Ports adapters / 501 stubs
Resolved 2026-12-26 — `get_ports()` uses `build_ports(session)`.
