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

Endpoint status: 4 of the 9 `/v1` endpoints are live (treaties, statements, exceptions, query-drafts); the remaining 5 (extractions, approvals, activation, reconcile, get-reconciliation) return `501 service_not_available`. Sync service adapters exist (`build_ports(session)`) but are not wired into `get_ports()`, which returns `default_ports()` stubs. Async/sync boundary risk: FastAPI deps are sync while services use a sync `Session`; ensure request-scoped sessions stay synchronous end-to-end.

## Data Flow

1. Ingestion: treaty files, EDGAR references, and statement JSON are accepted via `POST /v1/treaties` (raw `application/octet-stream` bytes plus a `filename` query parameter) and `POST /v1/statements` (statement JSON). EDGAR is reference-only (metadata plus checksum; no live retrieval).
2. Store raw: each payload is stored as a `RawDocument` with a SHA-256 checksum and metadata; statement JSON is stored with its own checksum and a `Statement` row (contract, period, line items).
3. LLM extraction: `POST /v1/rules/extractions` takes `{raw_document_id, payload}`, where the payload carries `contract_code`, `draft_type` and the fields of the matching schema in `app/extraction/schemas.py`. Invalid payloads are rejected (422); valid ones are stored as pending `ExtractionDraft`s.
4. Draft lifecycle: `pending` → `approved` or `rejected`, both terminal (`app/rules/service.py`); a second decision returns 409.
5. Promotion: approving a clause or addendum draft creates an inactive `RuleVersion` holding that one node, and returns its `rule_version_id`.
6. Activation: explicit, admin only. It requires the version's own draft to be approved and refuses (409) anything that would tie with an active rule under ADR-002. Active versions accumulate (base clause plus addenda); there is no deactivation endpoint yet.
7. Statement ingest: `POST /v1/statements` stores a `Statement` and is idempotent on (contract, statement ref, period), returning 200 when the resubmitted payload checksum matches and 201 otherwise.
8. Engine selection: the deterministic engine (`app/engine/resolution.py`) selects the active clause version and active addenda for the contract and date using the ADR-002 algorithm (Proposed).
9. Compute and reconcile: `POST /v1/reconcile` runs the engine on the stored statement and the contract's active rules, and stores an immutable result. A missing premium, loss or commission line yields `incomplete`.
10. Exceptions and queries: on discrepancy, an `Exception` is created and a formal `QueryDraft` is drafted with deterministic template wording (`app/exceptions/service.py`); `POST /v1/exceptions` and `POST /v1/query-drafts` are live, and a duplicate query draft for the same exception returns 200. An exception must cite a stored reconciliation of the same statement, with matching type, amounts and citation; `needs_review` is allowed only for results that did not pass.

Endpoint wiring notes: `app/api/ports.py` builds the services on the request's synchronous session.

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
- **Known Limitations — ports adapters.** `app/api/ports.py` ships `build_ports(session)` to wire the real services onto a request-scoped sync `Session`, but `get_ports()` in `app/api/deps.py` still returns `default_ports()` stubs, so extraction/approval/activation/reconciliation endpoints return `501 service_not_available`. Sync adapters are quarantined until wired; the async/sync boundary must be verified when wiring (services are synchronous on a sync `Session`).
See docs/OPEN_QUESTIONS.md for open questions.
