# Architecture

## Purpose & Scope

TreatyLedger is planned as a reinsurance treaty and statement verifier. It ingests treaty addenda and quarterly cedant statements, extracts versioned treaty clauses and addenda through LLM-assisted extraction drafts, computes exact premiums and commissions with a deterministic engine, and reconciles statements against treaty terms. This document set is planning only; the repository is greenfield and no implementation exists yet.

## System Architecture

| Component | Responsibility | Inputs/Outputs |
| --- | --- | --- |
| Ingestion | Accept treaty files, EDGAR references, and statement JSON; store each raw payload with a checksum and metadata | Treaty files, EDGAR references, statement JSON → RawDocument |
| LLM Extraction | Extract treaty clauses, addenda, and statement extraction drafts using a provider-agnostic structured-output LLM client (Recommended — pending final approval) | RawDocument → ExtractionDraft (clause, addendum, statement extraction drafts) |
| Rule Graph Store | Persist RawDocument, Statement, ExtractionDraft, RuleVersion, ClauseNode, AddendumNode, ReconciliationResult, Exception, and QueryDraft | Ingestion/LLM Extraction outputs → persisted graph entities |
| Deterministic Engine | Select the active clause version and active addenda for a contract and date, compute premiums and commissions, and reconcile computed values against the statement | Statement, active rule graph → ReconciliationResult with citations |
| Exception Agent | On discrepancy, create an Exception and draft a formal query to the cedant | ReconciliationResult → Exception, QueryDraft |
| Human Approval Gate | Every ExtractionDraft must be approved (or rejected) before its content is promoted; a RuleVersion can be active only if all contained clause/addendum extraction drafts are approved; activation is an explicit operation | ExtractionDraft → approval records; promoted RuleVersion → activation |
| Query Drafter | Draft a formal query to the cedant for each Exception | Exception → QueryDraft |

## Data Flow

1. Ingest: treaty files, EDGAR references, and statement JSON are accepted.
2. Store raw: each raw payload is stored as a RawDocument with a checksum and metadata.
3. LLM extraction: treaty clauses, addenda, and statement extraction are extracted into extraction drafts using a provider-agnostic structured-output LLM client (Recommended — pending final approval).
4. ExtractionDraft: each extraction output is recorded as an ExtractionDraft in the pending lifecycle state.
5. Human approval: each ExtractionDraft must be approved (or rejected) before its content is promoted.
6. Promote to rule graph: approved extraction drafts are promoted to RuleVersion, ClauseNode, and AddendumNode.
7. Activation: activation is an explicit operation; a RuleVersion can be active only if all contained clause/addendum extraction drafts are approved.
8. Statement ingest: statement JSON is ingested and stored.
9. Engine selection: the deterministic engine selects the active clause version and active addenda for the contract and date using the version resolution algorithm.
10. Compare and emit: compute premiums and commissions, compare with the statement, and emit a ReconciliationResult with citations; on discrepancy, create an Exception and a QueryDraft.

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

- LLM extraction may silently apply superseded clauses or hallucinate sliding-scale commission math; mitigated by the deterministic engine and citation of the exact clause/addendum.
- Version resolution ambiguities (addenda tie-breaks) may select the wrong active clause version; see docs/OPEN_QUESTIONS.md.
- Money representation bugs; mitigated by the integer paise rule and tests (ADR-004).
See docs/OPEN_QUESTIONS.md for open questions.
