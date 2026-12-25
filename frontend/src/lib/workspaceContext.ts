import { createContext, useContext } from 'react'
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

export interface WorkspaceState {
  treaties: TreatyResponse[]
  statements: StatementResponse[]
  extractions: ExtractionDraft[]
  ruleVersions: RuleVersion[]
  reconciliations: ReconciliationResult[]
  exceptions: ExceptionRecord[]
  queryDrafts: QueryDraft[]
  demoLoaded: boolean
}

export interface WorkspaceContextValue extends WorkspaceState {
  addTreaty: (treaty: TreatyResponse) => void
  addStatement: (statement: StatementResponse) => void
  addExtraction: (draft: ExtractionDraft) => void
  applyApprovalDecision: (decision: ApprovalDecisionResponse) => void
  applyRuleVersionActivation: (activated: ActivateRuleVersionResponse) => void
  upsertReconciliation: (result: ReconciliationResult) => void
  addException: (record: ExceptionRecord) => void
  addQueryDraft: (draft: QueryDraft) => void
  loadDemoFixture: () => void
  clearWorkspace: () => void
}

export const WorkspaceContext = createContext<WorkspaceContextValue | null>(null)

export function useWorkspace(): WorkspaceContextValue {
  const ctx = useContext(WorkspaceContext)
  if (!ctx) {
    throw new Error('useWorkspace must be used within a WorkspaceProvider')
  }
  return ctx
}
