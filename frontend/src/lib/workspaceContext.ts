import { createContext, useContext } from 'react'
import type {
  ExceptionRead,
  ExtractionDraftRead,
  QueryDraftRead,
  RawDocumentRead,
  ReconciliationResultRead,
  RuleVersionRead,
  StatementRead,
} from '../types/api.ts'

export interface WorkspaceState {
  treaties: RawDocumentRead[]
  statements: StatementRead[]
  extractions: ExtractionDraftRead[]
  ruleVersions: RuleVersionRead[]
  reconciliations: ReconciliationResultRead[]
  exceptions: ExceptionRead[]
  queryDrafts: QueryDraftRead[]
  demoLoaded: boolean
}

export interface WorkspaceContextValue extends WorkspaceState {
  addTreaty: (treaty: RawDocumentRead) => void
  addStatement: (statement: StatementRead) => void
  upsertExtraction: (draft: ExtractionDraftRead) => void
  upsertRuleVersion: (version: RuleVersionRead) => void
  upsertReconciliation: (result: ReconciliationResultRead) => void
  addException: (record: ExceptionRead) => void
  addQueryDraft: (draft: QueryDraftRead) => void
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
