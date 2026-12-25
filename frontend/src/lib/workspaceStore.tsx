/**
 * Session-scoped client workspace store aligned with accepted ADR-006.
 * List endpoints beyond the 9 documented routes remain deferred, so created
 * records and loaded demo fixtures are kept in session memory only.
 */

import { useCallback, useMemo, useState, type ReactNode } from 'react'
import {
  DEMO_EXCEPTION,
  DEMO_EXTRACTION_DRAFTS,
  DEMO_QUERY_DRAFT,
  DEMO_RAW_DOCUMENT,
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
  ExceptionRead,
  ExtractionDraftRead,
  QueryDraftRead,
  RawDocumentRead,
  ReconciliationResultRead,
  RuleVersionRead,
  StatementRead,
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

export function WorkspaceProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<WorkspaceState>(INITIAL_STATE)

  const addTreaty = useCallback((treaty: RawDocumentRead) => {
    setState((prev) => ({
      ...prev,
      treaties: prependUnique(prev.treaties, treaty),
    }))
  }, [])

  const addStatement = useCallback((statement: StatementRead) => {
    setState((prev) => ({
      ...prev,
      statements: prependUnique(prev.statements, statement),
    }))
  }, [])

  const upsertExtraction = useCallback((draft: ExtractionDraftRead) => {
    setState((prev) => ({
      ...prev,
      extractions: prependUnique(prev.extractions, draft),
    }))
  }, [])

  const upsertRuleVersion = useCallback((version: RuleVersionRead) => {
    setState((prev) => ({
      ...prev,
      ruleVersions: prependUnique(prev.ruleVersions, version),
    }))
  }, [])

  const upsertReconciliation = useCallback((result: ReconciliationResultRead) => {
    setState((prev) => ({
      ...prev,
      reconciliations: prependUnique(prev.reconciliations, result),
    }))
  }, [])

  const addException = useCallback((record: ExceptionRead) => {
    setState((prev) => ({
      ...prev,
      exceptions: prependUnique(prev.exceptions, record),
      queryDrafts: record.query_draft
        ? prependUnique(prev.queryDrafts, record.query_draft)
        : prev.queryDrafts,
    }))
  }, [])

  const addQueryDraft = useCallback((draft: QueryDraftRead) => {
    setState((prev) => ({
      ...prev,
      queryDrafts: prependUnique(prev.queryDrafts, draft),
    }))
  }, [])

  const loadDemoFixture = useCallback(() => {
    setState((prev) => {
      let extractions = prev.extractions
      for (const draft of DEMO_EXTRACTION_DRAFTS) {
        if (!extractions.some((item) => item.id === draft.id)) {
          extractions = [...extractions, draft]
        }
      }
      let ruleVersions = prev.ruleVersions
      for (const version of DEMO_RULE_VERSIONS) {
        if (!ruleVersions.some((item) => item.id === version.id)) {
          ruleVersions = [...ruleVersions, version]
        }
      }
      return {
        ...prev,
        treaties: prependUnique(prev.treaties, DEMO_RAW_DOCUMENT),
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
      upsertExtraction,
      upsertRuleVersion,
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
      upsertExtraction,
      upsertRuleVersion,
      upsertReconciliation,
      addException,
      addQueryDraft,
      loadDemoFixture,
      clearWorkspace,
    ],
  )

  return <WorkspaceContext.Provider value={value}>{children}</WorkspaceContext.Provider>
}
