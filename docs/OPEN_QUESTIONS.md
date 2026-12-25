# Open Questions

### Exact clause/addendum schema and precedence rules (base vs amendment clause kinds; addenda override semantics; tie-break rules)
Open — pending final approval (see ADR-002).

### Statement schema and line-item semantics (which line items map to premium, loss, commission; currency and units)
Open — pending final approval (see ADR-004 for the money convention).

### SEC EDGAR access (rate limits, authentication, which filings to ingest)
Open — pending final approval.

### LLM provider and prompt design (MVP: provider-agnostic client)
Resolved — provider-agnostic interface. The LLM client accepts any provider via configuration (provider, API key, base URL, model) at runtime; not locked to a single vendor. Prompt templates defined per extraction type (clause, addendum, statement).

### Auth model (roles analyst/admin for the endpoint permission assumptions)
Open — pending final approval.

### Concurrency control for rule version activation (row locking where invariant needs)
Open — pending final approval.

### Data retention and audit requirements
Open — pending final approval.

### Sliding-scale commission formula details (loss ratio thresholds/bands)
Open — pending final approval.

### Query draft wording requirements (legal sufficiency)
Open — pending final approval.

### List endpoints beyond the 9 documented
Open — pending final approval.

### Request/response field names beyond the entity sketch
Open — pending final approval.

### Error response codes for all endpoints
Open — pending final approval.

### Money display units
Open — pending final approval.

### ADR-001 vs frontend stack conflict (resolved by ADR-005)
Open — pending final approval.

### Missing design system docs (docs/design/DESIGN_SYSTEM.md, docs/design/SAAS_UI_POLICY.md, docs/design/pages/, client/src)
Open — pending final approval.

### Demo fixture location and whether demo mode requires auth
Open — pending final approval.

### Cedant reference semantics (is it PII?)
Open — pending final approval.
