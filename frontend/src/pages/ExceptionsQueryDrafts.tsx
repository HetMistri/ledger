import { useState, type FormEvent } from 'react'
import { Link, useSearchParams } from 'react-router'
import {
  Button,
  Card,
  CitationList,
  EmptyState,
  ErrorState,
  Input,
  MoneyAmount,
  MoneyDifference,
  Select,
  StatusBadge,
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useCreateException, useCreateQueryDraft } from '../hooks/index.ts'
import { parseRupeesToPaise } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import { MAX_ID_LENGTH, type ExceptionRead, type ExceptionType } from '../types/api.ts'

export function ExceptionsQueryDrafts() {
  const { exceptions, queryDrafts, reconciliations } = useWorkspace()
  const { pushToast } = useToast()
  const [searchParams] = useSearchParams()

  const createException = useCreateException()
  const createQueryDraft = useCreateQueryDraft()

  const [selectedExcId, setSelectedExcId] = useState<string | null>(exceptions[0]?.id ?? null)

  // POST /v1/exceptions (strict ADR-006 ExceptionCreateRequest)
  const [reconciliationId, setReconciliationId] = useState(
    searchParams.get('reconciliationId') ?? reconciliations[0]?.id ?? '',
  )
  const [statementId, setStatementId] = useState(
    searchParams.get('statementId') ?? reconciliations[0]?.statement_id ?? '',
  )
  const [exceptionType, setExceptionType] = useState<ExceptionType>('commission_overcharge')
  const [statedRupees, setStatedRupees] = useState('')
  const [computedRupees, setComputedRupees] = useState('')
  const [clauseCode, setClauseCode] = useState('COMM-SLIDING-01')
  const [addendumRef, setAddendumRef] = useState('')
  const [sourceDocId, setSourceDocId] = useState('')
  const [excErrors, setExcErrors] = useState<Record<string, string>>({})

  const paramReconId = searchParams.get('reconciliationId')
  const paramStmtId = searchParams.get('statementId')
  const paramsKey = `${paramReconId ?? ''}|${paramStmtId ?? ''}`
  const [appliedParamsKey, setAppliedParamsKey] = useState(paramsKey)
  if (paramsKey !== appliedParamsKey) {
    setAppliedParamsKey(paramsKey)
    if (paramReconId) setReconciliationId(paramReconId)
    if (paramStmtId) setStatementId(paramStmtId)
  }

  const selectedException =
    exceptions.find((item) => item.id === selectedExcId) ?? exceptions[0] ?? null

  const draftsForSelected = selectedException
    ? queryDrafts.filter((draft) => draft.exception_id === selectedException.id)
    : []

  const parsedStated = parseRupeesToPaise(statedRupees)
  const parsedComputed = parseRupeesToPaise(computedRupees)
  const previewDiff =
    parsedStated !== null && parsedComputed !== null ? parsedStated - parsedComputed : null

  const handleCreateException = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!reconciliationId.trim()) nextErrors.reconciliationId = 'Reconciliation ID is required.'
    if (!statementId.trim()) nextErrors.statementId = 'Statement ID is required.'
    if (!clauseCode.trim()) nextErrors.clauseCode = 'Citation clause_code is required.'
    if (parsedStated === null) nextErrors.statedRupees = 'Enter valid INR amount (max 2 decimals).'
    if (parsedComputed === null) {
      nextErrors.computedRupees = 'Enter valid INR amount (max 2 decimals).'
    }

    setExcErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0 || parsedStated === null || parsedComputed === null) {
      return
    }

    createException.mutate(
      {
        reconciliation_id: reconciliationId.trim(),
        statement_id: statementId.trim(),
        exception_type: exceptionType,
        stated_amount_paise: parsedStated,
        computed_amount_paise: parsedComputed,
        // Backend strictly enforces difference_paise === stated - computed
        difference_paise: parsedStated - parsedComputed,
        citation: {
          clause_code: clauseCode.trim(),
          addendum_ref: addendumRef.trim() || null,
          source_document_id: sourceDocId.trim() || null,
        },
      },
      {
        onSuccess: (created) => {
          setSelectedExcId(created.id)
          pushToast({
            tone: 'success',
            title: 'Exception & query draft created',
            message: `Exception ${created.id} created with draft ${created.query_draft.id}.`,
          })
          setStatedRupees('')
          setComputedRupees('')
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to create exception',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const handleFetchOrCreateQueryDraft = () => {
    if (!selectedException) return
    createQueryDraft.mutate(
      { exception_id: selectedException.id },
      {
        onSuccess: (draft) => {
          pushToast({
            tone: 'success',
            title: 'Query draft ready',
            message: `Draft ${draft.id} loaded from POST /v1/query-drafts.`,
          })
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Query draft request failed',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const handleCopyWording = async (wording: string) => {
    try {
      await navigator.clipboard.writeText(wording)
      pushToast({ tone: 'info', title: 'Copied query wording to clipboard' })
    } catch {
      pushToast({ tone: 'error', title: 'Clipboard access unavailable' })
    }
  }

  const columns: TableColumn<ExceptionRead>[] = [
    {
      key: 'id',
      header: 'Exception',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <StatusBadge status={row.exception_type} />
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.id} · recon {row.reconciliation_id}
          </span>
        </div>
      ),
    },
    {
      key: 'statement',
      header: 'Statement ID',
      render: (row) => <span className="mono">{row.statement_id}</span>,
    },
    {
      key: 'diff',
      header: 'Difference',
      align: 'right',
      render: (row) => <MoneyDifference differencePaise={row.difference_paise} />,
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
  ]

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Exceptions &amp; Query Drafts</h1>
          <p className="page-subtitle">
            Aligned with ADR-006: <code>POST /v1/exceptions</code> returns both the exception and
            its deterministic template <code>query_draft</code>; <code>POST /v1/query-drafts</code>{' '}
            is idempotent by <code>exception_id</code>.
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Load Demo Exception
        </Link>
      </header>

      <div className="grid-2">
        <Card
          title="Exceptions"
          description="Select an exception row to inspect its formal query draft wording."
          noPadding
        >
          {exceptions.length === 0 ? (
            <EmptyState
              title="No exceptions recorded in this session"
              description="Create an exception or load the synthetic demo scenario."
            />
          ) : (
            <Table
              caption="Exceptions list"
              columns={columns}
              rows={exceptions}
              getRowKey={(row) => row.id}
              selectedRowKey={selectedException?.id ?? null}
              onRowClick={(row) => setSelectedExcId(row.id)}
            />
          )}
        </Card>

        <Card
          title="Create Exception"
          description="POST /v1/exceptions — strictly enforces difference_paise = stated − computed."
        >
          <form className="stack" onSubmit={handleCreateException} noValidate>
            {createException.isError && (
              <ErrorState error={createException.error} title="Exception creation failed" />
            )}
            <div className="grid-2">
              <Input
                label="Reconciliation ID"
                placeholder="e.g. recon-demo-2026-q1"
                value={reconciliationId}
                maxLength={MAX_ID_LENGTH}
                onChange={(e) => setReconciliationId(e.target.value)}
                error={excErrors.reconciliationId}
                required
              />
              <Input
                label="Statement ID"
                placeholder="e.g. stmt-demo-2026-q1"
                value={statementId}
                maxLength={MAX_ID_LENGTH}
                onChange={(e) => setStatementId(e.target.value)}
                error={excErrors.statementId}
                required
              />
            </div>
            <Select
              label="Exception Type"
              value={exceptionType}
              onChange={(e) => setExceptionType(e.target.value as ExceptionType)}
            >
              <option value="commission_overcharge">commission_overcharge</option>
              <option value="commission_underaccrual">commission_underaccrual</option>
              <option value="premium_mismatch">premium_mismatch</option>
              <option value="loss_mismatch">loss_mismatch</option>
              <option value="needs_review">needs_review</option>
            </Select>
            <div className="grid-2">
              <Input
                label="Stated Amount (INR)"
                inputMode="decimal"
                placeholder="3250000.00"
                value={statedRupees}
                onChange={(e) => setStatedRupees(e.target.value)}
                error={excErrors.statedRupees}
                required
              />
              <Input
                label="Computed Amount (INR)"
                inputMode="decimal"
                placeholder="3000000.00"
                value={computedRupees}
                onChange={(e) => setComputedRupees(e.target.value)}
                error={excErrors.computedRupees}
                required
              />
            </div>
            {previewDiff !== null && (
              <div style={{ fontSize: '0.8125rem' }}>
                Computed difference:{' '}
                <MoneyDifference differencePaise={previewDiff} />
              </div>
            )}
            <div className="grid-3">
              <Input
                label="Clause Code"
                value={clauseCode}
                onChange={(e) => setClauseCode(e.target.value)}
                error={excErrors.clauseCode}
                required
              />
              <Input
                label="Addendum Ref (Opt.)"
                placeholder="ADD-2026-02"
                value={addendumRef}
                onChange={(e) => setAddendumRef(e.target.value)}
              />
              <Input
                label="Source Doc ID (Opt.)"
                placeholder="raw-demo-treaty-001"
                value={sourceDocId}
                onChange={(e) => setSourceDocId(e.target.value)}
              />
            </div>
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={createException.isPending}>
                Create Exception &amp; Draft
              </Button>
            </div>
          </form>
        </Card>
      </div>

      {selectedException && (
        <div className="stack" style={{ gap: 20 }}>
          <Card
            title={`Exception Detail — ${selectedException.exception_type}`}
            description={`ID: ${selectedException.id} · Reconciliation: ${selectedException.reconciliation_id} · Statement: ${selectedException.statement_id}`}
            actions={
              <div className="row">
                <StatusBadge status={selectedException.status} />
                <Button
                  size="sm"
                  variant="secondary"
                  loading={createQueryDraft.isPending}
                  onClick={handleFetchOrCreateQueryDraft}
                >
                  Sync Query Draft
                </Button>
              </div>
            }
          >
            <div className="stack">
              <div className="grid-3">
                <div>
                  <span className="metric-label" style={{ display: 'block', marginBottom: 2 }}>
                    Stated Amount
                  </span>
                  <MoneyAmount paise={selectedException.stated_amount_paise} showExactPaise />
                </div>
                <div>
                  <span className="metric-label" style={{ display: 'block', marginBottom: 2 }}>
                    Computed Amount
                  </span>
                  <MoneyAmount paise={selectedException.computed_amount_paise} showExactPaise />
                </div>
                <div>
                  <span className="metric-label" style={{ display: 'block', marginBottom: 2 }}>
                    Difference (Stated − Computed)
                  </span>
                  <MoneyDifference differencePaise={selectedException.difference_paise} />
                </div>
              </div>
              <CitationList citations={[selectedException.citation]} defaultExpandedFirst />
              {createQueryDraft.isError && (
                <ErrorState error={createQueryDraft.error} title="Query draft request failed" />
              )}
            </div>
          </Card>

          <Card
            title="Formal Query Draft Wording"
            description="Deterministic template output (no LLM; legal sufficiency remains open in OPEN_QUESTIONS.md)."
          >
            {draftsForSelected.length === 0 ? (
              <EmptyState
                title="No query draft loaded"
                description="Click 'Sync Query Draft' to fetch or create it via POST /v1/query-drafts."
              />
            ) : (
              <div className="stack" style={{ gap: 20 }}>
                {draftsForSelected.map((draft) => (
                  <div key={draft.id} className="stack">
                    <div className="row-between">
                      <div className="row" style={{ gap: 8 }}>
                        <strong className="mono">{draft.id}</strong>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          Cedant: <code className="mono">{draft.cedant_ref}</code> · Statement:{' '}
                          <code className="mono">{draft.statement_ref}</code>
                        </span>
                        <StatusBadge status={draft.status} />
                      </div>
                      <Button
                        size="sm"
                        variant="secondary"
                        onClick={() => void handleCopyWording(draft.wording)}
                      >
                        Copy Wording
                      </Button>
                    </div>
                    <pre className="query-draft-box">{draft.wording}</pre>
                  </div>
                ))}
              </div>
            )}
          </Card>
        </div>
      )}
    </div>
  )
}
