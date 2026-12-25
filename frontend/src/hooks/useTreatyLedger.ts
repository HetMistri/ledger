/**
 * TanStack Query hooks aligned with accepted ADR-006 endpoints.
 * Mutations only update session workspace state AFTER backend confirmation.
 */

import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { treatyLedgerApi } from '../api/endpoints.ts'
import { queryKeys } from '../lib/queryClient.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type {
  ExceptionCreateRequest,
  ExtractionCreateRequest,
  ExtractionDecisionRequest,
  QueryDraftCreateRequest,
  ReconcileRequest,
  StatementDocument,
  UploadTreatyInput,
} from '../types/api.ts'

export function useCreateTreaty() {
  const { addTreaty } = useWorkspace()
  return useMutation({
    mutationFn: (input: UploadTreatyInput) => treatyLedgerApi.createTreaty(input),
    onSuccess: (rawDoc) => {
      addTreaty(rawDoc)
    },
  })
}

export function useCreateStatement() {
  const { addStatement } = useWorkspace()
  return useMutation({
    mutationFn: (payload: StatementDocument) => treatyLedgerApi.createStatement(payload),
    onSuccess: (statement) => {
      addStatement(statement)
    },
  })
}

export function useCreateExtraction() {
  const { upsertExtraction } = useWorkspace()
  return useMutation({
    mutationFn: (payload: ExtractionCreateRequest) => treatyLedgerApi.createExtraction(payload),
    onSuccess: (draft) => {
      upsertExtraction(draft)
    },
  })
}

export function useDecideExtractionApproval() {
  const { upsertExtraction } = useWorkspace()
  return useMutation({
    mutationFn: ({
      extractionId,
      decision,
    }: {
      extractionId: string
      decision: ExtractionDecisionRequest
    }) => treatyLedgerApi.decideExtractionApproval(extractionId, decision),
    onSuccess: (draft) => {
      upsertExtraction(draft)
    },
  })
}

export function useActivateRuleVersion() {
  const { upsertRuleVersion } = useWorkspace()
  return useMutation({
    mutationFn: (versionId: string) => treatyLedgerApi.activateRuleVersion(versionId),
    onSuccess: (version) => {
      upsertRuleVersion(version)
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
    mutationFn: (payload: ExceptionCreateRequest) => treatyLedgerApi.createException(payload),
    onSuccess: (record) => {
      addException(record)
    },
  })
}

export function useCreateQueryDraft() {
  const { addQueryDraft } = useWorkspace()
  return useMutation({
    mutationFn: (payload: QueryDraftCreateRequest) => treatyLedgerApi.createQueryDraft(payload),
    onSuccess: (draft) => {
      addQueryDraft(draft)
    },
  })
}
