/**
 * Typed endpoint map covering strictly the 9 accepted ADR-006 endpoints.
 * Undocumented list endpoints are intentionally NOT called.
 */

import { apiRequest } from './client.ts'
import type {
  ExceptionCreateRequest,
  ExceptionRead,
  ExtractionCreateRequest,
  ExtractionDecisionRequest,
  ExtractionDraftRead,
  QueryDraftCreateRequest,
  QueryDraftRead,
  RawDocumentRead,
  ReconcileRequest,
  ReconciliationResultRead,
  RuleVersionRead,
  StatementDocument,
  StatementRead,
  UploadTreatyInput,
} from '../types/api.ts'

export const API_PATHS = {
  treaties: '/v1/treaties',
  statements: '/v1/statements',
  ruleExtractions: '/v1/rules/extractions',
  ruleApproval: (extractionId: string) =>
    `/v1/rules/approvals/${encodeURIComponent(extractionId)}`,
  activateRuleVersion: (versionId: string) =>
    `/v1/rule-versions/${encodeURIComponent(versionId)}/activate`,
  reconcile: '/v1/reconcile',
  reconciliationById: (reconciliationId: string) =>
    `/v1/reconcile/${encodeURIComponent(reconciliationId)}`,
  exceptions: '/v1/exceptions',
  queryDrafts: '/v1/query-drafts',
} as const

export const treatyLedgerApi = {
  /** POST /v1/treaties — raw application/octet-stream bytes + ?filename=. */
  createTreaty(input: UploadTreatyInput, signal?: AbortSignal): Promise<RawDocumentRead> {
    const query = new URLSearchParams({ filename: input.filename }).toString()
    const rawBody =
      input.content instanceof Uint8Array
        ? new Blob([new Uint8Array(input.content)], {
            type: input.contentType ?? 'application/octet-stream',
          })
        : input.content
    return apiRequest<RawDocumentRead>(`${API_PATHS.treaties}?${query}`, {
      method: 'POST',
      rawBody,
      contentType: 'application/octet-stream',
      signal,
    })
  },

  /** POST /v1/statements — strict StatementDocument JSON (201 created / 200 replay). */
  createStatement(payload: StatementDocument, signal?: AbortSignal): Promise<StatementRead> {
    return apiRequest<StatementRead>(API_PATHS.statements, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  /** POST /v1/rules/extractions — creates pending ExtractionDraftRead (201 / 501 stub). */
  createExtraction(
    payload: ExtractionCreateRequest,
    signal?: AbortSignal,
  ): Promise<ExtractionDraftRead> {
    return apiRequest<ExtractionDraftRead>(API_PATHS.ruleExtractions, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  /** POST /v1/rules/approvals/{extraction_id} — approve/reject draft (200 / 501 stub). */
  decideExtractionApproval(
    extractionId: string,
    payload: ExtractionDecisionRequest,
    signal?: AbortSignal,
  ): Promise<ExtractionDraftRead> {
    return apiRequest<ExtractionDraftRead>(API_PATHS.ruleApproval(extractionId), {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  /** POST /v1/rule-versions/{version_id}/activate — admin role required (200 / 501 stub). */
  activateRuleVersion(versionId: string, signal?: AbortSignal): Promise<RuleVersionRead> {
    return apiRequest<RuleVersionRead>(API_PATHS.activateRuleVersion(versionId), {
      method: 'POST',
      signal,
    })
  },

  /** POST /v1/reconcile — run deterministic reconciliation (201 / 501 stub). */
  runReconciliation(
    payload: ReconcileRequest,
    signal?: AbortSignal,
  ): Promise<ReconciliationResultRead> {
    return apiRequest<ReconciliationResultRead>(API_PATHS.reconcile, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  /** GET /v1/reconcile/{reconciliation_id} — fetch result by ID (200 / 501 stub). */
  getReconciliation(
    reconciliationId: string,
    signal?: AbortSignal,
  ): Promise<ReconciliationResultRead> {
    return apiRequest<ReconciliationResultRead>(API_PATHS.reconciliationById(reconciliationId), {
      method: 'GET',
      signal,
    })
  },

  /** POST /v1/exceptions — creates ExceptionRead + nested QueryDraftRead (201). */
  createException(payload: ExceptionCreateRequest, signal?: AbortSignal): Promise<ExceptionRead> {
    return apiRequest<ExceptionRead>(API_PATHS.exceptions, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  /** POST /v1/query-drafts — creates or returns existing QueryDraftRead (201 / 200). */
  createQueryDraft(payload: QueryDraftCreateRequest, signal?: AbortSignal): Promise<QueryDraftRead> {
    return apiRequest<QueryDraftRead>(API_PATHS.queryDrafts, {
      method: 'POST',
      body: payload,
      signal,
    })
  },
}
