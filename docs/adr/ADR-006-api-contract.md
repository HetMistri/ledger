# ADR-006: API Contract, Auth Mode, Error Envelope, and Exception/Query Draft MVP

## Status

Accepted — 2026-12-25 (explicit project-owner approval of Decisions 1–8 and task contract TL-D-API-001)

## Context

Person D must expose the 9 documented `/v1/*` endpoints while Person B (extraction & rule graph) and Person C (deterministic engine) are not yet implemented, ADR-002 and ADR-003 are Accepted (2026-12-25), and auth/field-name/error-code/list-endpoint/query-wording questions were open. The API must not invent business rules, must keep confidential document content out of logs and errors, and must support integer-paise money end to end (ADR-004).

## Decision

1. **Auth (`TL_AUTH_MODE = local | bearer`)**:
   - A single `AuthContext` dependency in `app/api/deps.py` drives authorization; `/` and `/health` are unauthenticated.
   - `local` (default, local demo only) returns `actor_id="local"` with `{"admin", "analyst"}` roles; no PII.
   - `bearer` requires `Authorization: Bearer <token>`, matches static tokens `TL_API_TOKEN_ADMIN` / `TL_API_TOKEN_ANALYST` with `hmac.compare_digest`, maps to non-PII `actor_id` `"admin"` or `"analyst"`, denies by default (`401` missing/invalid, `403` wrong role), and denies all requests when no tokens are configured.
2. **Error envelope**: `{"error": {"code": str, "message": str, "details": list[str]}}` with statuses `400`, `401`, `403`, `404`, `409`, `413`, `415`, `422`, `501`, `500`. `IngestionError` status codes from Person A are mapped directly; `RequestValidationError` details include only error locations and types (`loc: type`), never input values or document content.
3. **Endpoint scope**: strictly the 9 documented `/v1/*` endpoints; additional list endpoints are deferred.
4. **Schemas**: strict Pydantic v2, `snake_case`, integer paise INR only (no floats), reusing `StatementDocument`, `StatementLine`, and `EdgarReference` from Person A.
5. **Service wiring & ports**: `POST /v1/treaties` and `POST /v1/statements` call Person A's `IngestionService` directly; `app/api/ports.py` defines `ExtractionService`, `RuleVersionService`, and `ReconciliationService` Protocols whose default adapters raise `ServiceUnavailableError` → `501 service_not_available` until Person B/C land.
6. **D2 exception & query drafts**: `ExceptionRecord` and `QueryDraft` tables plus Alembic `0002_exceptions_query_drafts`; deterministic template `wording` built with integer paise-to-INR formatting, no LLM, no claim of legal sufficiency, no external delivery. Demo overcharge = `25,000,000 paise` (`250,000 INR`).
7. **Settings**: `get_settings()` cached factory with local SQLite/storage/auth defaults; production supplies explicit `DATABASE_URL` and bearer tokens via environment.

## Consequences

- The full 9-endpoint OpenAPI surface is available immediately; five B/C-dependent endpoints deterministically return `501` instead of fabricating results.
- Auth is deny-by-default once `TL_AUTH_MODE=bearer`; `local` mode is explicitly non-secure and intended for local demo only.
- Legal sufficiency of query wording, list endpoints, analyst/admin authorization beyond roles, concurrency for activation, and ADR-002/003 business semantics remain open.
- `POST /v1/treaties` accepts raw `application/octet-stream` bytes with a `filename` query parameter instead of multipart/form-data because `python-multipart` is not an approved/installed dependency; Person A's filename and magic-byte validation still apply.

## Alternatives

| Approach | Verdict |
| --- | --- |
| JWT / OAuth identity provider | Deferred — needs PII/identity approval |
| RFC 9457 `problem+json` error body | Deferred — fixed `error` envelope approved for MVP |
| List endpoints added in D1 | Deferred — avoids unapproved scope expansion |
| LLM-generated query wording | Rejected for MVP — LLM output is a suggestion, never authoritative |


## Implementation note (2026-12-25 audit)

Sync service adapters exist in `backend/app/api/ports.py` (`build_ports(session)`) but `get_ports()` returns `default_ports()` stubs, so extraction/approval/activation/reconciliation endpoints return `501 service_not_available`. Wire adapters to enable those 5 endpoints.
