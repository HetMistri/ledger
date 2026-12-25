/**
 * TanStack Query hooks for the 9 documented TreatyLedger API endpoints.
 *
 * Mutations only update session workspace state AFTER backend confirmation,
 * ensuring the UI never implies success before the server responds.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { treatyLedgerApi } from '../api/endpoints.ts'
import { queryKeys } from '../lib/queryClient.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type {
  ApprovalDecisionRequest,
  CreateExceptionRequest,
  CreateExtractionRequest,
  CreateQueryDraftRequest,
  CreateStatementRequest,
  CreateTreatyRequest,
  ReconcileRequest,
} from '../types/api.ts'

export function useCreateTreaty() {
  const { addTreaty } = useWorkspace()
  return useMutation({
    mutationFn: (payload: CreateTreatyRequest) => treatyLedgerApi.createTreaty(payload),
    onSuccess: (treaty) => {
      addTreaty(treaty)
    },
  })
}

export function useCreateStatement() {
  const { addStatement } = useWorkspace()
  return useMutation({
    mutationFn: (payload: CreateStatementRequest) => treatyLedgerApi.createStatement(payload),
    onSuccess: (statement) => {
      addStatement(statement)
    },
  })
}

export function useCreateExtraction() {
  const { addExtraction } = useWorkspace()
  return useMutation({
    mutationFn: (payload: CreateExtractionRequest) => treatyLedgerApi.createExtraction(payload),
    onSuccess: (draft) => {
      addExtraction(draft)
    },
  })
}

export function useDecideExtractionApproval() {
  const { applyApprovalDecision } = useWorkspace()
  return useMutation({
    mutationFn: ({
      extractionId,
      decision,
    }: {
      extractionId: string
      decision: ApprovalDecisionRequest
    }) => treatyLedgerApi.decideExtractionApproval(extractionId, decision),
    onSuccess: (result) => {
      applyApprovalDecision(result)
    },
  })
}

export function useActivateRuleVersion() {
  const { applyRuleVersionActivation } = useWorkspace()
  return useMutation({
    mutationFn: (versionId: string) => treatyLedgerApi.activateRuleVersion(versionId),
    onSuccess: (activated) => {
      applyRuleVersionActivation(activated)
    },
  })
}

export function useRunReconciliation() {
  const { upsertReconciliation } = useWorkspace()
  const qc = useQueryClient()
  return useMutation({
    mutationFn: (payload: ReconcileRequest) => treatyLedgerApi.runReconciliation(payload),
    onSuccess: (result) => {
      upsertReconciliation(result)
      qc.setQueryData(queryKeys.reconciliation(result.id), result)
    },
  })
}

export function useReconciliationQuery(reconciliationId: string | null) {
  const { upsertReconciliation } = useWorkspace()
  const enabled = Boolean(reconciliationId && reconciliationId.trim().length > 0)

  return useQuery({
    queryKey: queryKeys.reconciliation(reconciliationId ?? ''),
    enabled,
    queryFn: async ({ signal }) => {
      const result = await treatyLedgerApi.getReconciliation(reconciliationId!, signal)
      upsertReconciliation(result)
      return result
    },
  })
}

export function useCreateException() {
  const { addException } = useWorkspace()
  return useMutation({
    mutationFn: (payload: CreateExceptionRequest) => treatyLedgerApi.createException(payload),
    onSuccess: (record) => {
      addException(record)
    },
  })
}

export function useCreateQueryDraft() {
  const { addQueryDraft } = useWorkspace()
  return useMutation({
    mutationFn: (payload: CreateQueryDraftRequest) => treatyLedgerApi.createQueryDraft(payload),
    onSuccess: (draft) => {
      addQueryDraft(draft)
    },
  })
}
