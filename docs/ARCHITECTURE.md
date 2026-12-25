# Architecture

## Purpose & Scope

TreatyLedger is a reinsurance treaty and statement verifier. It ingests treaty addenda and quarterly cedant statements, extracts versioned treaty clauses and addenda through LLM-assisted extraction drafts, computes exact premiums and commissions with a deterministic engine, and reconciles statements against treaty terms. The repository now contains implemented foundational scaffolding, ingestion, extraction and rule-graph models and services, a deterministic engine and reconciliation, exception and query-draft generation, a FastAPI surface with nine documented endpoints, and a React/Vite/TypeScript frontend. Phase completion: Phase 1 COMPLETE (100%), Phase 2 DONE (100%), Phase 3 IMPLEMENTED (100%), Phase 4 DONE (100%), Phase 5 DONE (100%), Phase 6 PARTIAL (~67%; 4 of the 9 API endpoints live and 5 return `501 service_not_available`), Phases 7–9 DONE (100%). Phases 1–5 and 7–9 are complete; the project is implemented through the partial Phase 6 state. Remaining work is Phase 6 endpoint wiring (the five B/C-dependent endpoints currently return `501 service_not_available`) plus running the full end-to-end demo; deferred cleanups and risks are listed under Risks.

## System Architecture

| Component | Responsibility | Inputs/Outputs | Status |
| --- | --- | --- | --- |
| Ingestion | Accept treaty files, EDGAR references, and statement JSON; store each raw payload with a checksum and metadata | Treaty files, EDGAR references, statement JSON → RawDocument | Implemented (`app/ingestion/*`; API `POST /v1/treaties`, `POST /v1/statements`) |
| LLM Extraction | Extract treaty clauses, addenda, and statement extraction drafts using a provider-agnostic structured-output LLM client (Recommended — pending final approval) | RawDocument → ExtractionDraft (clause, addendum, statement extraction drafts) | Implemented at model/service level (`app/extraction/*`, `app/rules/models.py`); `POST /v1/rules/extractions` returns 501 until port wiring |
| Rule Graph Store | Persist RawDocument, Statement, ExtractionDraft, RuleVersion, ClauseNode, AddendumNode, ReconciliationResult, Exception, and QueryDraft | Ingestion/LLM Extraction outputs → persisted graph entities | Implemented (`app/rules/models.py`, migrations `0002_rule_graph` and `0002_exceptions_query_drafts` merged by `0003_merge_heads`); approve/activate endpoints return 501 |
| Deterministic Engine | Select the active clause version and active addenda for a contract and date, compute premiums and commissions, and reconcile computed values against the statement | Statement, active rule graph → ReconciliationResult with citations | Implemented (`app/engine/*`; 25 unittest tests incl. demo case); `POST /v1/reconcile` and `GET /v1/reconcile/{reconciliation_id}` return 501 until port wiring |
| Exception Agent | On discrepancy, create an Exception and draft a formal query to the cedant | ReconciliationResult → Exception, QueryDraft | Implemented (`app/exceptions/service.py`); endpoints live |
| Human Approval Gate | Every ExtractionDraft must be approved (or rejected) before its content is promoted; a RuleVersion can be active only if all contained clause/addendum extraction drafts are approved; activation is an explicit operation | ExtractionDraft → approval records; promoted RuleVersion → activation | Implemented as a state machine in `app/rules/service.py` (API endpoints 501); ADR-003 remains Proposed |
| Query Drafter | Draft a formal query to the cedant for each Exception | Exception → QueryDraft | Implemented inside `app/exceptions/service.py` (`create_or_get_query_draft`); endpoint live |

Endpoint status for the 9 documented endpoints: 4 live (`POST /v1/treaties`, `POST /v1/statements`, `POST /v1/exceptions`, `POST /v1/query-drafts`); 5 stubbed and returning `501 service_not_available` (`POST /v1/rules/extractions`, `POST /v1/rules/approvals/{extraction_id}`, `POST /v1/rule-versions/{version_id}/activate`, `POST /v1/reconcile`, `GET /v1/reconcile/{reconciliation_id}`).

## Data Flow

1. Ingestion: treaty files, EDGAR references, and statement JSON are accepted via `POST /v1/treaties` (raw `application/octet-stream` bytes plus a `filename` query parameter) and `POST /v1/statements` (statement JSON). EDGAR is reference-only (metadata plus checksum; no live retrieval).
2. Store raw: each payload is stored as a `RawDocument` with a SHA-256 checksum and metadata; statement JSON is stored with its own checksum and a `Statement` row (contract, period, line items).
3. LLM extraction: treaty clauses, addenda, and statement extraction are extracted into extraction drafts using a provider-agnostic structured-output LLM client (`app/extraction/*`). `POST /v1/rules/extractions` currently returns 501 until the extraction port is wired.
4. Draft lifecycle: each extraction output is an `ExtractionDraft` in the pending lifecycle (`pending` → `approved` or `rejected`, both terminal). The state machine lives in `app/rules/service.py`; `POST /v1/rules/approvals/{extraction_id}` returns 501 until wired.
5. Promotion: approved drafts are promoted to a `RuleVersion` plus `ClauseNode`/`AddendumNode` via `promote_to_rule_version` (it falls back to `date.today()` when `effective_from` is absent — see Risks).
6. Activation: activation is explicit via `POST /v1/rule-versions/{version_id}/activate` (501 until wired). The service requires every extraction draft for the contract to be approved — stricter than ADR-003, which requires only all drafts contained in the rule version. ADR-003 remains Proposed.
7. Statement ingest: `POST /v1/statements` stores a `Statement` and is idempotent on (contract, statement ref, period), returning 200 when the resubmitted payload checksum matches and 201 otherwise.
8. Engine selection: the deterministic engine (`app/engine/resolution.py`) selects the active clause version and active addenda for the contract and date using the ADR-002 algorithm (Proposed).
9. Compute and reconcile: the engine computes premiums and commissions, compares them with the statement, and emits a `ReconciliationResult` with citations (`app/engine/reconcile.py`); `POST /v1/reconcile` returns 501 until the engine port is wired. The engine itself is implemented and covered by 25 tests.
10. Exceptions and queries: on discrepancy, an `Exception` is created and a formal `QueryDraft` is drafted with deterministic template wording (`app/exceptions/service.py`); `POST /v1/exceptions` and `POST /v1/query-drafts` are live, and a duplicate query draft for the same exception returns 200.

Endpoint wiring notes: the five B/C-dependent endpoints — `POST /v1/rules/extractions`, `POST /v1/rules/approvals/{extraction_id}`, `POST /v1/rule-versions/{version_id}/activate`, `POST /v1/reconcile`, and `GET /v1/reconcile/{reconciliation_id}` — currently return `501 service_not_available` (stubbed in `backend/app/api/ports.py`) even though the underlying services are implemented. The other four endpoints are live.

## Version Resolution & Addendum Precedence

Recommended — pending final approval. The version resolution algorithm, restated as steps:

1. For a contract and date, a clause version is a candidate for a clause code if its effective_from <= date and (its effective_to is null or effective_to >= date).
2. Among the active clause versions for a clause code, the active clause version is the one with the highest version (greatest version number).
3. An addendum is active for a date if its target clause code matches and its effective_from <= date and (its effective_to is null or effective_to >= date).
4. If multiple active addenda target the same clause, choose by greatest effective_from, then greatest version_number, then greatest source_order.
5. Addenda override matching clause fields; additive fields are merged with addendum precedence.

## Demo Case

The statement states a 32.5% commission (325,000,000 paise) on a premium of 1,000,000,000 paise (10,000,000 INR; INR/paise convention per ADR-004). The contractually required commission is 30% (300,000,000 paise), derived from the active addendum plus loss ratio. The overcharge is 2.5% of the premium = 25,000,000 paise (250,000 INR). The engine must report the overcharge and cite the exact overriding clause/addendum.

## API Contract Summary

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

Implemented API contract: `ADR-006` (Accepted) fixes auth mode (`TL_AUTH_MODE=local|bearer`), the `{"error": {"code", "message", "details"}}` envelope, strict snake_case schemas with integer paise, and `501 service_not_available` for B/C-dependent endpoints via `app/api/ports.py`. List endpoints beyond these 9 are deferred. `POST /v1/treaties` accepts raw `application/octet-stream` bytes with a `filename` query parameter (no multipart dependency approved). D2 adds `ExceptionRecord` and `QueryDraft` tables (`0002_exceptions_query_drafts`) with deterministic template query wording (integer paise-to-INR formatting; legal sufficiency open).

## Data Model Sketch

| Entity | Key fields |
| --- | --- |
| RawDocument | id, checksum, source, metadata |
| Statement | id, source, statement reference, line items, currency/units |
| ExtractionDraft | id, contract code, clause/addendum payload, lifecycle status (pending/approved/rejected) |
| RuleVersion | id, contract code, version number, effective_from, effective_to, source (approved extraction drafts) |
| ClauseNode | id, rule version, clause code, version, content |
| AddendumNode | id, rule version, target clause code, version, source order, content |
| ReconciliationResult | id, statement reference, computed vs stated values, discrepancies, citations |
| Exception | id, reconciliation reference, type, description, status |
| QueryDraft | id, exception reference, cedant reference, wording, status |

## Money Rules

All monetary values are integer paise (INR). No floating-point arithmetic is used in the financial computation path. Conversion between paise and decimal display units happens only at presentation boundaries (see ADR-004).

## Non-Goals

Production hardening, multi-tenant scale, payments, CV processing, real-time streaming.

## Risks

- **Integration / async gap.** `app/extraction/service.py` and `app/rules/service.py` are async and require an `AsyncSession`, but `app/db/session.py` yields a synchronous `sqlalchemy.orm.Session` and the API routes are synchronous; those services are not wired into the live endpoints (they return 501). Wiring them requires a consistent async/sync boundary and session strategy.
- **Coverage gap.** No functional test imports `app.rules.models`; the rule-graph models, approval state machine, and activation preconditions are verified only by inspection/import checks, not by functional tests. Add tests that import and exercise `app/rules/models.py`.
- **Lint nit.** `ruff check .` reports 21 errors, including 5 `I001` import-sorting diagnostics (plus `F401`, `UP017`, `UP035`, `RUF022`, `UP006`, `SIM102`, `TRY201`, `PYI034`, and `PYI036`). These are non-blocking for documentation but should be cleaned up.
- **Foreign-key type mismatch.** Rule-graph IDs are `uuid.UUID` (PostgreSQL `UUID`) while `RawDocument.id` is `String(36)`; `app/rules/models.py` deliberately omits some FKs (e.g. `source_document_id`) because the type mismatch would block FK DDL. Resolve the ID type/representation before enabling relational foreign keys.
- **ADRs pending approval.** ADR-002 (version resolution) and ADR-003 (approval gate) remain Proposed; implementation follows the recommended behavior without approved sign-off. Activation is stricter than ADR-003 because it checks every extraction draft for the contract, not only drafts contained in the rule version.
- **Business-logic review.** `promote_to_rule_version` falls back to `date.today()` when `effective_from` is missing, which can silently assign an unintended effective date; activation scope (all contract drafts) also needs review against the approved policy. Require an explicit/validated `effective_from` and confirm activation semantics.
- LLM extraction may silently apply superseded clauses or hallucinate sliding-scale commission math; mitigated by the deterministic engine and citation of the exact clause/addendum.
- Version resolution ambiguities (addenda tie-breaks) may select the wrong active clause version; see docs/OPEN_QUESTIONS.md.
- Money representation bugs; mitigated by the integer paise rule and tests (ADR-004).
- **Audit findings (Person C/E, APPROVED with 0 BLOCKER / 0 MAJOR; 5 MINOR, 2 NIT):**
  - E2-001 (MINOR): `parseRupeesToPaise` accepts malformed comma placement (should reject) — `frontend/src/lib/format.ts`.
  - E2-002 (MINOR): frontend API request types omit the backend `max_length=36` constraints on some ID fields — `frontend/src/types/api.ts` vs `backend/app/api/schemas.py`.
  - E3-001 (MINOR): demo fixture query-draft wording and discrepancy summary do not match backend deterministic generation — `frontend/src/lib/demoFixture.ts` vs `backend/app/exceptions/service.py` / `backend/app/engine/reconcile.py`.
  - E4-001 (MINOR): discrepancy banner status derived only from commission difference, not actual discrepancy kind — `frontend/src/pages/ReconciliationResults.tsx`.
  - E4-002 (MINOR): activation-by-ID form fabricates a placeholder `RuleVersionRead` — `frontend/src/pages/RuleManagement.tsx`.
  - E5-001 (NIT): `formatPaise` docstring example does not match actual output — `frontend/src/lib/format.ts`.
  - E5-002 (NIT): `frontend/src/App.css` is unused (remove or wire).
- **Backend engine test gaps (minor, non-blocking):** addenda effective-window exclusion tests; invalid window on non-matching records; zero-premium with loss>0; rate>10000 rejection test; missing clause path; non-integer paise inputs; `stated_premium_paise`/`stated_loss_paise` overrides.
- **Frontend has no automated tests** (build/lint pass only).
See docs/OPEN_QUESTIONS.md for open questions.
