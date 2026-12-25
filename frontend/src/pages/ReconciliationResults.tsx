import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  Badge,
  Button,
  Card,
  CitationList,
  EmptyState,
  ErrorState,
  Input,
  LoadingState,
  MoneyAmount,
  MoneyDifference,
  StatusBadge,
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useReconciliationQuery, useRunReconciliation } from '../hooks/index.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import { MAX_ID_LENGTH, type ReconciliationResultRead } from '../types/api.ts'

interface ComparisonRow {
  field: string
  label: string
  computed_paise: number | null
  stated_paise: number | null
  difference_paise: number | null
}

function buildComparisonRows(result: ReconciliationResultRead): ComparisonRow[] {
  const keys = Array.from(
    new Set([...Object.keys(result.computed_amounts), ...Object.keys(result.stated_amounts)]),
  )
  return keys.map((field) => {
    // A figure that was not reported or computed is unknown, not zero.
    const computed = result.computed_amounts[field] ?? null
    const stated = result.stated_amounts[field] ?? null
    return {
      field,
      label: field.charAt(0).toUpperCase() + field.slice(1).replaceAll('_', ' '),
      computed_paise: computed,
      stated_paise: stated,
      difference_paise: computed === null || stated === null ? null : stated - computed,
    }
  })
}

export function ReconciliationResults() {
  const { reconciliations, statements } = useWorkspace()
  const { pushToast } = useToast()

  const runReconciliation = useRunReconciliation()

  const [selectedId, setSelectedId] = useState<string | null>(reconciliations[0]?.id ?? null)

  // POST /v1/reconcile (strict: statement_id, resolution_date)
  const [statementId, setStatementId] = useState(statements[0]?.id ?? '')
  const [resolutionDate, setResolutionDate] = useState(statements[0]?.period_end ?? '')
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  // GET /v1/reconcile/{reconciliation_id}
  const [lookupInput, setLookupInput] = useState('')
  const [lookupId, setLookupId] = useState<string | null>(null)
  const lookupQuery = useReconciliationQuery(lookupId)

  const selectedResult =
    reconciliations.find((item) => item.id === selectedId) ??
    (lookupQuery.data?.id === selectedId ? lookupQuery.data : null) ??
    reconciliations[0] ??
    lookupQuery.data ??
    null

  const handleRun = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!statementId.trim()) nextErrors.statementId = 'Statement ID is required.'
    if (!resolutionDate) nextErrors.resolutionDate = 'Resolution date is required.'

    setFormErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    runReconciliation.mutate(
      {
        statement_id: statementId.trim(),
        resolution_date: resolutionDate,
      },
      {
        onSuccess: (result) => {
          setSelectedId(result.id)
          pushToast({
            tone: result.discrepancies.length > 0 ? 'info' : 'success',
            title:
              result.discrepancies.length > 0 ? 'Discrepancy detected' : 'Reconciliation completed',
            message: `Result ${result.id} returned with ${result.citations.length} citation(s).`,
          })
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Reconciliation failed',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const handleLookup = (event: FormEvent) => {
    event.preventDefault()
    const trimmed = lookupInput.trim()
    if (!trimmed) return
    setLookupId(trimmed)
    setSelectedId(trimmed)
  }

  const listColumns: TableColumn<ReconciliationResultRead>[] = [
    {
      key: 'id',
      header: 'Reconciliation',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <div className="row" style={{ gap: 6 }}>
            <strong className="mono">{row.id}</strong>
            {row.is_synthetic_demo && <Badge tone="info">Synthetic Demo</Badge>}
          </div>
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            statement {row.statement_id}
          </span>
        </div>
      ),
    },
    {
      key: 'commission_diff',
      header: 'Commission Variance',
      align: 'right',
      render: (row) => {
        const computed = row.computed_amounts.commission
        const stated = row.stated_amounts.commission
        if (computed === undefined || stated === undefined) return <span>—</span>
        return <MoneyDifference differencePaise={stated - computed} />
      },
    },
    {
      key: 'discrepancies',
      header: 'Discrepancies',
      align: 'right',
      render: (row) => <span className="tabular">{row.discrepancies.length}</span>,
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
  ]

  const comparisonColumns: TableColumn<ComparisonRow>[] = [
    {
      key: 'metric',
      header: 'Metric',
      render: (row) => <strong>{row.label}</strong>,
    },
    {
      key: 'computed',
      header: 'Computed (Treaty)',
      align: 'right',
      render: (row) =>
        row.computed_paise === null ? '—' : <MoneyAmount paise={row.computed_paise} showExactPaise />,
    },
    {
      key: 'stated',
      header: 'Stated (Cedant)',
      align: 'right',
      render: (row) =>
        row.stated_paise === null ? '—' : <MoneyAmount paise={row.stated_paise} showExactPaise />,
    },
    {
      key: 'difference',
      header: 'Difference (Stated − Computed)',
      align: 'right',
      render: (row) =>
        row.difference_paise === null ? (
          '—'
        ) : (
          <MoneyDifference differencePaise={row.difference_paise} />
        ),
    },
  ]

  const selectedComparisonRows = selectedResult ? buildComparisonRows(selectedResult) : []
  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Reconciliation Results</h1>
          <p className="page-subtitle">
            Aligned with ADR-006 <code>ReconciliationResultRead</code>: compares integer-paise{' '}
            <code>computed_amounts</code> vs <code>stated_amounts</code> with attached citations.
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Open Demo Mode
        </Link>
      </header>

      <div className="grid-2">
        <Card
          title="Run Reconciliation"
          description="POST /v1/reconcile — strict payload { statement_id, resolution_date }."
        >
          <form className="stack" onSubmit={handleRun} noValidate>
            {runReconciliation.isError && (
              <ErrorState error={runReconciliation.error} title="Reconciliation failed" />
            )}
            <Input
              label="Statement ID"
              placeholder="e.g. stmt-demo-2026-q1"
              value={statementId}
              maxLength={MAX_ID_LENGTH}
              onChange={(e) => setStatementId(e.target.value)}
              error={formErrors.statementId}
              required
            />
            <Input
              label="Resolution Date"
              type="date"
              value={resolutionDate}
              onChange={(e) => setResolutionDate(e.target.value)}
              error={formErrors.resolutionDate}
              required
            />
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={runReconciliation.isPending}>
                Run Reconciliation
              </Button>
            </div>
          </form>
        </Card>

        <Card
          title="Fetch Reconciliation by ID"
          description="GET /v1/reconcile/{reconciliation_id} — stale-while-revalidate caching enabled."
        >
          <form className="stack" onSubmit={handleLookup}>
            <Input
              label="Reconciliation ID"
              placeholder="e.g. recon-demo-2026-q1"
              value={lookupInput}
              maxLength={MAX_ID_LENGTH}
              onChange={(e) => setLookupInput(e.target.value)}
            />
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="secondary" loading={lookupQuery.isFetching}>
                Fetch Result
              </Button>
            </div>
            {lookupQuery.isLoading && <LoadingState label="Fetching reconciliation result…" rows={2} />}
            {lookupQuery.isError && (
              <ErrorState
                error={lookupQuery.error}
                title="Lookup failed"
                onRetry={() => void lookupQuery.refetch()}
              />
            )}
            {lookupQuery.isFetching && lookupQuery.data && (
              <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                Refreshing in background; keeping previously loaded data visible.
              </span>
            )}
          </form>
        </Card>
      </div>

      <Card title="Results List" noPadding>
        {reconciliations.length === 0 ? (
          <EmptyState
            title="No reconciliation results yet"
            description="Run a reconciliation above, fetch one by ID, or load the synthetic demo scenario."
            action={
              <Link to="/demo" className="btn btn-primary btn-sm">
                Load Demo Result
              </Link>
            }
          />
        ) : (
          <Table
            caption="Reconciliation results"
            columns={listColumns}
            rows={reconciliations}
            getRowKey={(row) => row.id}
            selectedRowKey={selectedResult?.id ?? null}
            onRowClick={(row) => setSelectedId(row.id)}
          />
        )}
      </Card>

      {selectedResult && (
        <div className="stack" style={{ gap: 20 }}>
          {selectedResult.discrepancies.length > 0 ? (
            <div className="banner banner-danger" role="alert">
              <div className="stack-sm">
                <div className="row" style={{ gap: 8 }}>
                  <strong>Discrepancy Detected</strong>
                  {selectedResult.discrepancies.map((item) => (
                    <StatusBadge
                      key={String(item.field)}
                      status={String(item.exception_type ?? 'needs_review')}
                    />
                  ))}
                  {selectedResult.is_synthetic_demo && <Badge tone="info">Synthetic Demo</Badge>}
                </div>
                <span>
                  {typeof selectedResult.discrepancies[0]?.summary === 'string'
                    ? selectedResult.discrepancies[0].summary
                    : `${selectedResult.discrepancies.length} discrepancy item(s) returned.`}
                </span>
              </div>
              <Link
                to={`/exceptions?reconciliationId=${encodeURIComponent(selectedResult.id)}&statementId=${encodeURIComponent(selectedResult.statement_id)}`}
                className="btn btn-secondary btn-sm"
              >
                Create Exception
              </Link>
            </div>
          ) : selectedResult.status === 'passed' ? (
            <div className="banner banner-success" role="status">
              <span>
                <strong>No Discrepancies:</strong> Status is <code>{selectedResult.status}</code>.
              </span>
            </div>
          ) : (
            <div className="banner banner-warning" role="alert">
              <span>
                <strong>Not verified</strong> (<code>{selectedResult.status}</code>):{' '}
                {selectedResult.warnings?.join(' ') || 'The result needs manual review.'}
              </span>
            </div>
          )}

          <Card
            title={`Comparison — ${selectedResult.id}`}
            description={`Statement ID ${selectedResult.statement_id}`}
            actions={<StatusBadge status={selectedResult.status} />}
            noPadding
          >
            <Table
              caption="Computed vs stated comparison"
              columns={comparisonColumns}
              rows={selectedComparisonRows}
              getRowKey={(row) => row.field}
            />
          </Card>

          <Card
            title="Clause & Addendum Citations"
            description="Expand each citation to inspect clause_code, addendum_ref, and source_document_id."
          >
            <CitationList citations={selectedResult.citations} defaultExpandedFirst />
          </Card>
        </div>
      )}
    </div>
  )
}
