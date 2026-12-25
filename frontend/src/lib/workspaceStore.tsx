/**
 * Session-scoped client workspace store.
 *
 * Because backend list endpoints beyond the 9 documented routes are unresolved
 * (see docs/OPEN_QUESTIONS.md and docs/FRONTEND.md), this store retains items
 * created via mutations and explicitly loaded demo fixtures so screens can
 * display recent lists without calling undocumented GET list endpoints.
 *
 * All authoritative state mutations still go through the backend API hooks.
 */

import { useCallback, useMemo, useState, type ReactNode } from 'react'
import {
  DEMO_EXCEPTION,
  DEMO_EXTRACTION_DRAFTS,
  DEMO_QUERY_DRAFT,
  DEMO_RECONCILIATION_RESULT,
  DEMO_RULE_VERSIONS,
  DEMO_STATEMENT,
} from './demoFixture.ts'
import {
  WorkspaceContext,
  type WorkspaceContextValue,
  type WorkspaceState,
} from './workspaceContext.ts'
import type {
  ActivateRuleVersionResponse,
  ApprovalDecisionResponse,
  ExceptionRecord,
  ExtractionDraft,
  QueryDraft,
  ReconciliationResult,
  RuleVersion,
  StatementResponse,
  TreatyResponse,
} from '../types/api.ts'

const INITIAL_STATE: WorkspaceState = {
  treaties: [],
  statements: [],
  extractions: [],
  ruleVersions: [],
  reconciliations: [],
  exceptions: [],
  queryDrafts: [],
  demoLoaded: false,
}

function prependUnique<T extends { id: string }>(items: T[], next: T): T[] {
  return [next, ...items.filter((item) => item.id !== next.id)]
}

function recomputeRuleVersionCounts(
  version: RuleVersion,
  extractions: ExtractionDraft[],
): RuleVersion {
  if (version.extraction_draft_ids.length === 0) return version
  const linked = extractions.filter(
    (d) => d.rule_version_id === version.id || version.extraction_draft_ids.includes(d.id),
  )
  if (linked.length === 0) return version

  const approvedCount = linked.filter((d) => d.status === 'approved').length
  const pendingCount = linked.filter((d) => d.status === 'pending').length
  const rejectedCount = linked.filter((d) => d.status === 'rejected').length

  const nextStatus =
    version.status === 'active' || version.status === 'superseded'
      ? version.status
      : pendingCount === 0 && rejectedCount === 0 && approvedCount === linked.length
        ? 'eligible'
        : 'draft'

  return {
    ...version,
    approved_count: approvedCount,
    pending_count: pendingCount,
    rejected_count: rejectedCount,
    status: nextStatus,
  }
}

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<WorkspaceState>(INITIAL_STATE)

  const addTreaty = useCallback((treaty: TreatyResponse) => {
    setState((prev) => ({
      ...prev,
      treaties: prependUnique(prev.treaties, treaty),
    }))
  }, [])

  const addStatement = useCallback((statement: StatementResponse) => {
    setState((prev) => ({
      ...prev,
      statements: prependUnique(prev.statements, statement),
    }))
  }, [])

  const addExtraction = useCallback((draft: ExtractionDraft) => {
    setState((prev) => {
      const extractions = prependUnique(prev.extractions, draft)
      let ruleVersions = prev.ruleVersions
      if (draft.rule_version_id) {
        const existing = ruleVersions.find((v) => v.id === draft.rule_version_id)
        if (existing) {
          ruleVersions = ruleVersions.map((v) => {
            if (v.id !== draft.rule_version_id) return v
            const ids = v.extraction_draft_ids.includes(draft.id)
              ? v.extraction_draft_ids
              : [...v.extraction_draft_ids, draft.id]
            return recomputeRuleVersionCounts({ ...v, extraction_draft_ids: ids }, extractions)
          })
        } else {
          const newVersion: RuleVersion = recomputeRuleVersionCounts(
            {
              id: draft.rule_version_id,
              contract_code: draft.contract_code,
              version_number: draft.version_number,
              effective_from: draft.effective_from,
              effective_to: draft.effective_to,
              status: 'draft',
              extraction_draft_ids: [draft.id],
              approved_count: 0,
              pending_count: 0,
              rejected_count: 0,
              created_at: draft.created_at,
            },
            extractions,
          )
          ruleVersions = prependUnique(ruleVersions, newVersion)
        }
      }
      return { ...prev, extractions, ruleVersions }
    })
  }, [])

  const applyApprovalDecision = useCallback((decision: ApprovalDecisionResponse) => {
    setState((prev) => {
      const extractions = prev.extractions.map((draft) =>
        draft.id === decision.extraction_id
          ? {
              ...draft,
              status: decision.status,
              reviewer_note: decision.reviewer_note ?? draft.reviewer_note,
              decided_at: decision.decided_at ?? new Date().toISOString(),
            }
          : draft,
      )
      const ruleVersions = prev.ruleVersions.map((version) =>
        recomputeRuleVersionCounts(version, extractions),
      )
      return { ...prev, extractions, ruleVersions }
    })
  }, [])

  const applyRuleVersionActivation = useCallback((activated: ActivateRuleVersionResponse) => {
    setState((prev) => ({
      ...prev,
      ruleVersions: prev.ruleVersions.map((version) => {
        if (version.id === activated.id) {
          return {
            ...version,
            status: activated.status,
            activated_at: activated.activated_at,
          }
        }
        if (version.contract_code === activated.contract_code && version.status === 'active') {
          return { ...version, status: 'superseded' }
        }
        return version
      }),
    }))
  }, [])

  const upsertReconciliation = useCallback((result: ReconciliationResult) => {
    setState((prev) => ({
      ...prev,
      reconciliations: prependUnique(prev.reconciliations, result),
    }))
  }, [])

  const addException = useCallback((record: ExceptionRecord) => {
    setState((prev) => ({
      ...prev,
      exceptions: prependUnique(prev.exceptions, record),
    }))
  }, [])

  const addQueryDraft = useCallback((draft: QueryDraft) => {
    setState((prev) => ({
      ...prev,
      queryDrafts: prependUnique(prev.queryDrafts, draft),
      exceptions: prev.exceptions.map((exc) =>
        exc.id === draft.exception_id && exc.status === 'open'
          ? { ...exc, status: 'query_drafted' }
          : exc,
      ),
    }))
  }, [])

  const loadDemoFixture = useCallback(() => {
    setState((prev) => {
      let extractions = prev.extractions
      for (const draft of DEMO_EXTRACTION_DRAFTS) {
        if (!extractions.some((e) => e.id === draft.id)) {
          extractions = [...extractions, draft]
        }
      }
      let ruleVersions = prev.ruleVersions
      for (const version of DEMO_RULE_VERSIONS) {
        if (!ruleVersions.some((v) => v.id === version.id)) {
          ruleVersions = [...ruleVersions, version]
        }
      }
      return {
        ...prev,
        statements: prependUnique(prev.statements, DEMO_STATEMENT),
        extractions,
        ruleVersions,
        reconciliations: prependUnique(prev.reconciliations, DEMO_RECONCILIATION_RESULT),
        exceptions: prependUnique(prev.exceptions, DEMO_EXCEPTION),
        queryDrafts: prependUnique(prev.queryDrafts, DEMO_QUERY_DRAFT),
        demoLoaded: true,
      }
    })
  }, [])

  const clearWorkspace = useCallback(() => {
    setState(INITIAL_STATE)
  }, [])

  const value = useMemo<WorkspaceContextValue>(
    () => ({
      ...state,
      addTreaty,
      addStatement,
      addExtraction,
      applyApprovalDecision,
      applyRuleVersionActivation,
      upsertReconciliation,
      addException,
      addQueryDraft,
      loadDemoFixture,
      clearWorkspace,
    }),
    [
      state,
      addTreaty,
      addStatement,
      addExtraction,
      applyApprovalDecision,
      applyRuleVersionActivation,
      upsertReconciliation,
      addException,
      addQueryDraft,
      loadDemoFixture,
      clearWorkspace,
    ],
  )

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
}
