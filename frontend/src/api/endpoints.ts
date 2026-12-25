/**
 * Typed endpoint map covering exactly the 9 documented TreatyLedger endpoints
 * (see docs/FRONTEND.md and docs/ARCHITECTURE.md).
 *
 * Undocumented list endpoints are intentionally NOT called or fabricated here.
 */

import { apiRequest } from './client.ts'
import type {
  ActivateRuleVersionResponse,
  ApprovalDecisionRequest,
  ApprovalDecisionResponse,
  CreateExceptionRequest,
  CreateExtractionRequest,
  CreateQueryDraftRequest,
  CreateStatementRequest,
  CreateTreatyRequest,
  ExceptionRecord,
  ExtractionDraft,
  QueryDraft,
  ReconcileRequest,
  ReconciliationResult,
  StatementResponse,
  TreatyResponse,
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
  createTreaty(payload: CreateTreatyRequest, signal?: AbortSignal): Promise<TreatyResponse> {
    return apiRequest<TreatyResponse>(API_PATHS.treaties, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  createStatement(
    payload: CreateStatementRequest,
    signal?: AbortSignal,
  ): Promise<StatementResponse> {
    return apiRequest<StatementResponse>(API_PATHS.statements, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  createExtraction(
    payload: CreateExtractionRequest,
    signal?: AbortSignal,
  ): Promise<ExtractionDraft> {
    return apiRequest<ExtractionDraft>(API_PATHS.ruleExtractions, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  decideExtractionApproval(
    extractionId: string,
    payload: ApprovalDecisionRequest,
    signal?: AbortSignal,
  ): Promise<ApprovalDecisionResponse> {
    return apiRequest<ApprovalDecisionResponse>(API_PATHS.ruleApproval(extractionId), {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  activateRuleVersion(
    versionId: string,
    signal?: AbortSignal,
  ): Promise<ActivateRuleVersionResponse> {
    return apiRequest<ActivateRuleVersionResponse>(API_PATHS.activateRuleVersion(versionId), {
      method: 'POST',
      signal,
    })
  },

  runReconciliation(
    payload: ReconcileRequest,
    signal?: AbortSignal,
  ): Promise<ReconciliationResult> {
    return apiRequest<ReconciliationResult>(API_PATHS.reconcile, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  getReconciliation(
    reconciliationId: string,
    signal?: AbortSignal,
  ): Promise<ReconciliationResult> {
    return apiRequest<ReconciliationResult>(API_PATHS.reconciliationById(reconciliationId), {
      method: 'GET',
      signal,
    })
  },

  createException(
    payload: CreateExceptionRequest,
    signal?: AbortSignal,
  ): Promise<ExceptionRecord> {
    return apiRequest<ExceptionRecord>(API_PATHS.exceptions, {
      method: 'POST',
      body: payload,
      signal,
    })
  },

  createQueryDraft(payload: CreateQueryDraftRequest, signal?: AbortSignal): Promise<QueryDraft> {
    return apiRequest<QueryDraft>(API_PATHS.queryDrafts, {
      method: 'POST',
      body: payload,
      signal,
    })
  },
}
