# Architecture

## Purpose & Scope

TreatyLedger is a reinsurance treaty and statement verifier. It ingests treaty addenda and quarterly cedant statements, extracts versioned treaty clauses and addenda through LLM-assisted extraction drafts, computes exact premiums and commissions with a deterministic engine, and reconciles statements against treaty terms. The repository now contains implemented foundational scaffolding, ingestion, extraction and rule-graph models and services, a deterministic engine and reconciliation, exception and query-draft generation, a FastAPI surface with nine documented endpoints, and a React/Vite/TypeScript frontend. Phase completion: Phase 1 COMPLETE (100%), Phase 2 DONE (100%), Phase 3 IMPLEMENTED (100%), Phase 4 DONE (100%), Phase 5 DONE (100%), Phase 6 DONE (100%), Phases 7–9 DONE (100%). All 9 `/v1` endpoints are live and backed by the database.

## System Architecture

| Component | Responsibility | Inputs/Outputs | Status |
| --- | --- | --- | --- |
| Ingestion | Accept treaty files, EDGAR references, and statement JSON; store each raw payload with a checksum and metadata | Treaty files, EDGAR references, statement JSON → RawDocument | Implemented (`app/ingestion/*`; API `POST /v1/treaties`, `POST /v1/statements`) |
| LLM Extraction | Extract treaty clauses, addenda, and statement extraction drafts using a provider-agnostic LLM client with pluggable provider adapters (OpenAI, Anthropic, Gemini, Kilo Code Gateway) selected by `LLM_PROVIDER` via `create_llm_provider()`; API keys read from env vars only | RawDocument → ExtractionDraft (clause, addendum, statement extraction drafts) | Implemented at model/service level (`app/extraction/*`, `app/rules/models.py`); API `POST /v1/rules/extractions` live (pre-validated payload path) |
| Rule Graph Store | Persist RawDocument, Statement, ExtractionDraft, RuleVersion, ClauseNode, AddendumNode, ReconciliationResult, Exception, and QueryDraft | Ingestion/LLM Extraction outputs → persisted graph entities | Implemented (`app/rules/models.py`, migrations `0002_rule_graph` and `0002_exceptions_query_drafts` merged by `0003_merge_heads`) |
| Deterministic Engine | Select the active clause version and active addenda for a contract and date, compute premiums and commissions, and reconcile computed values against the statement | Statement, active rule graph → ReconciliationResult with citations | Implemented (`app/engine/*`; 25 unittest tests incl. demo case); API `POST /v1/reconcile`, `GET /v1/reconcile/{reconciliation_id}` |
| Exception Agent | On discrepancy, create an Exception and draft a formal query to the cedant | ReconciliationResult → Exception, QueryDraft | Implemented (`app/exceptions/service.py`); endpoints live |
| Human Approval Gate | Every ExtractionDraft must be approved (or rejected) before its content is promoted; a RuleVersion can be active only if all contained clause/addendum extraction drafts are approved; activation is an explicit operation | ExtractionDraft → approval records; promoted RuleVersion → activation | Implemented as a state machine in `app/rules/service.py` with live endpoints; ADR-003 Accepted (2026-12-25) |
| Query Drafter | Draft a formal query to the cedant for each Exception | Exception → QueryDraft | Implemented inside `app/exceptions/service.py` (`create_or_get_query_draft`); endpoint live |

Endpoint status: All 9 `/v1` endpoints are live and backed by the database. `get_ports()` wires the services to a request-scoped sync `Session` through `build_ports(session)`.

## Data Flow

1. Ingestion: treaty files, EDGAR references, and statement JSON are accepted via `POST /v1/treaties` (raw `application/octet-stream` bytes plus a `filename` query parameter) and `POST /v1/statements` (statement JSON). EDGAR is reference-only (metadata plus checksum; no live retrieval).
2. Store raw: each payload is stored as a `RawDocument` with a SHA-256 checksum and metadata; statement JSON is stored with its own checksum and a `Statement` row (contract, period, line items).
3. LLM extraction: two paths. `POST /v1/rules/extractions` takes `{raw_document_id, payload}`, where the payload carries `contract_code`, `draft_type` and the fields of the matching schema in `app/extraction/schemas.py`. Invalid payloads are rejected (422); valid ones are stored as pending `ExtractionDraft`s via `create_extraction_draft` (the pre-validated payload path). The LLM-powered path `create_extraction_draft_from_document(raw_document_id, contract_code, draft_type, document_text)` reads raw document text, calls the configured provider via `LLMClient.extract_structured`, re-validates structured output against the schema, and persists a pending draft. Provider selection is via `LLM_PROVIDER` (default `openai`); API keys are `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `KILO_API_KEY`. Provider HTTP errors map to typed `LLMProviderError`s (retryable: 429/5xx) and surface as 422/502/503 API errors without echoing document content.
4. Draft lifecycle: `pending` → `approved` or `rejected`, both terminal (`app/rules/service.py`); a second decision returns 409.
5. Promotion: approving a clause or addendum draft creates an inactive `RuleVersion` holding that one node, and returns its `rule_version_id`.
6. Activation: explicit, admin only. It requires the version's own draft to be approved and refuses (409) anything that would tie with an active rule under ADR-002. Active versions accumulate (base clause plus addenda); there is no deactivation endpoint yet.
7. Statement ingest: `POST /v1/statements` stores a `Statement` and is idempotent on (contract, statement ref, period), returning 200 when the resubmitted payload checksum matches and 201 otherwise.
8. Engine selection: the deterministic engine (`app/engine/resolution.py`) selects the active clause version and active addenda for the contract and date using the ADR-002 algorithm (Accepted, ADR-002).
9. Compute and reconcile: `POST /v1/reconcile` runs the engine on the stored statement and the contract's active rules, and stores an immutable result. A missing premium, loss or commission line yields `incomplete`.
10. Exceptions and queries: on discrepancy, an `Exception` is created and a formal `QueryDraft` is drafted with deterministic template wording (`app/exceptions/service.py`); `POST /v1/exceptions` and `POST /v1/query-drafts` are live, and a duplicate query draft for the same exception returns 200. An exception must cite a stored reconciliation of the same statement, with matching type, amounts and citation; `needs_review` is allowed only for results that did not pass.

Endpoint wiring notes: `app/api/ports.py` builds the services on the request's synchronous session.

## LLM Providers & Extraction Paths

### Provider-agnostic design

`app/extraction/providers.py` defines thin provider adapters, each translating `complete(messages)` into its provider's chat API and returning raw assistant text:

- `OpenAIProvider` — OpenAI `/chat/completions`, `Authorization: Bearer <OPENAI_API_KEY>`, default model `gpt-4o`.
- `AnthropicProvider` — Anthropic Messages API `/v1/messages`, `x-api-key: <ANTHROPIC_API_KEY>` plus `anthropic-version`, default model `claude-3-5-sonnet-20241022`.
- `GeminiProvider` — Google Gemini `generateContent`, `Authorization: Bearer <GEMINI_API_KEY>`, default model `gemini-1.5-pro`.
- `KiloCodeGatewayProvider` — OpenAI-compatible chat completions, `Authorization: Bearer <KILO_API_KEY>`, default model `kilo-auto/free`.

The factory `create_llm_provider(provider_name=None)` selects the provider from the `LLM_PROVIDER` environment variable (default `openai`) and raises `LLMProviderError` for unknown names. `LLMClient` keeps its existing `HttpLLMProvider` default when the factory is not used, so unsetting `LLM_PROVIDER` leaves default client behavior unchanged.

Retry, validation, and idempotency are owned by `LLMClient`; providers remain interchangeable and the retry policy is consistent across providers. Transport errors map to typed `LLMProviderError`s; status codes 429/500/502/503/504 are retryable; other 4xx are permanent. API keys are read from environment variables only and are never hardcoded or included in exception messages.

### Two extraction paths

| Path | Function | Input | Behavior |
| --- | --- | --- | --- |
| Pre-validated payload | `create_extraction_draft(raw_document_id, payload)` | `contract_code`, `draft_type`, schema-matched fields | Validates payload against `app/extraction/schemas.py`; stores pending `ExtractionDraft`. Rejected with 422 on invalid payload. |
| LLM-powered | `create_extraction_draft_from_document(raw_document_id, contract_code, draft_type, document_text)` | Raw document text | Selects provider via `LLM_PROVIDER`; calls `LLMClient.extract_structured` with the type-specific prompt and schema; re-validates output; stores pending `ExtractionDraft`. Surfaces 404 (missing document), 422 (invalid draft type / empty text / invalid LLM output), 502/503 (provider unavailable or misconfigured). |

Both paths produce the same draft shape (`draft_to_dict`) and leave the draft `pending` for human approval before promotion.

### POST /v1/rules/extractions wiring status

`POST /v1/rules/extractions` is live and backed by the database. It wires the pre-validated payload path (`create_extraction_draft`) through `ExtractionPort` in `app/api/ports.py`. The LLM-powered path (`create_extraction_draft_from_document`) is implemented at the service layer but is not yet wired into an endpoint; it requires `LLM_PROVIDER` plus the matching provider API key to be configured before live extraction can run.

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

Implemented API contract: `ADR-006` (Accepted) fixes auth mode (`TL_AUTH_MODE=local|bearer`), the `{"error": {"code", "message", "details"}}` envelope, strict snake_case schemas with integer paise, and service ports in `app/api/ports.py`. List endpoints beyond these 9 are deferred. `POST /v1/treaties` accepts raw `application/octet-stream` bytes with a `filename` query parameter (no multipart dependency approved). D2 adds `ExceptionRecord` and `QueryDraft` tables (`0002_exceptions_query_drafts`) with deterministic template query wording (integer paise-to-INR formatting; legal sufficiency open).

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

- **ADRs accepted.** ADR-002 (version resolution) and ADR-003 (approval gate) are Accepted (2026-12-25); implementation follows the approved behavior. The audit findings and engine test gaps recorded on 2026-12-25 are fixed.
- LLM extraction may silently apply superseded clauses or hallucinate sliding-scale commission math; mitigated by the deterministic engine and citation of the exact clause/addendum.
- Version resolution ambiguities (addenda tie-breaks) may select the wrong active clause version; see docs/OPEN_QUESTIONS.md.
- Money representation bugs; mitigated by the integer paise rule and tests (ADR-004).
- **Frontend tests are limited** to formatting helpers and static component rendering; screens and click behaviour are not covered.
See docs/OPEN_QUESTIONS.md for open questions.
