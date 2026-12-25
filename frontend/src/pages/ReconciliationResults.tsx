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
  PercentText,
  StatusBadge,
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useReconciliationQuery, useRunReconciliation } from '../hooks/index.ts'
import { formatDate } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type { ReconciliationMetricComparison, ReconciliationResult } from '../types/api.ts'

export function ReconciliationResults() {
  const { reconciliations, statements } = useWorkspace()
  const { pushToast } = useToast()

  const runReconciliation = useRunReconciliation()

  const [selectedId, setSelectedId] = useState<string | null>(reconciliations[0]?.id ?? null)

  // Run reconciliation form
  const [statementId, setStatementId] = useState(statements[0]?.id ?? '')
  const [contractCode, setContractCode] = useState(statements[0]?.contract_code ?? '')
  const [resolutionDate, setResolutionDate] = useState(statements[0]?.period_end ?? '')
  const [ruleVersionId, setRuleVersionId] = useState('')
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  // Fetch by ID (GET /v1/reconcile/{reconciliation_id})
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
    if (!contractCode.trim()) nextErrors.contractCode = 'Contract code is required.'
    if (!resolutionDate) nextErrors.resolutionDate = 'Resolution date is required.'

    setFormErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    runReconciliation.mutate(
      {
        statement_id: statementId.trim(),
        contract_code: contractCode.trim(),
        resolution_date: resolutionDate,
        rule_version_id: ruleVersionId.trim() || null,
      },
      {
        onSuccess: (result) => {
          setSelectedId(result.id)
          pushToast({
            tone: result.has_discrepancy ? 'info' : 'success',
            title: result.has_discrepancy ? 'Discrepancy detected' : 'Reconciliation matched',
            message: `Result ${result.id} saved with ${result.citations.length} citation(s).`,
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

  const listColumns: TableColumn<ReconciliationResult>[] = [
    {
      key: 'statement',
      header: 'Statement',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <div className="row" style={{ gap: 6 }}>
            <strong className="mono">{row.statement_reference}</strong>
            {row.is_synthetic_demo && <Badge tone="info">Synthetic Demo</Badge>}
          </div>
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.id} · {row.contract_code}
          </span>
        </div>
      ),
    },
    {
      key: 'date',
      header: 'Resolution Date',
      render: (row) => <span className="tabular">{formatDate(row.resolution_date)}</span>,
    },
    {
      key: 'overcharge',
      header: 'Variance',
      align: 'right',
      render: (row) => (
        <MoneyDifference differencePaise={row.overcharge_paise} currency={row.currency} />
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
  ]

  const comparisonColumns: TableColumn<ReconciliationMetricComparison>[] = [
    {
      key: 'metric',
      header: 'Line Metric',
      render: (row) => <strong>{row.label}</strong>,
    },
    {
      key: 'computed',
      header: 'Computed (Treaty)',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyAmount
            paise={row.computed_paise}
            currency={selectedResult?.currency ?? 'INR'}
          />
          {row.computed_bps !== null && row.computed_bps !== undefined && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <PercentText bps={row.computed_bps} />
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'stated',
      header: 'Stated (Cedant)',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyAmount
            paise={row.stated_paise}
            currency={selectedResult?.currency ?? 'INR'}
          />
          {row.stated_bps !== null && row.stated_bps !== undefined && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <PercentText bps={row.stated_bps} />
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'difference',
      header: 'Difference (Stated − Computed)',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyDifference
            differencePaise={row.difference_paise}
            currency={selectedResult?.currency ?? 'INR'}
          />
          {row.difference_bps !== null && row.difference_bps !== undefined && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <PercentText bps={row.difference_bps} showSign />
            </span>
          )}
        </div>
      ),
    },
  ]

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Reconciliation Results</h1>
          <p className="page-subtitle">
            Deterministic comparison of computed vs stated premium, loss, and commission in integer
            paise (INR) with clause and addendum citations.
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Open Demo Mode
        </Link>
      </header>

      <div className="grid-2">
        <Card
          title="Run Reconciliation"
          description="POST /v1/reconcile — evaluates the active rule version for an explicit resolution date."
        >
          <form className="stack" onSubmit={handleRun} noValidate>
            {runReconciliation.isError && (
              <ErrorState error={runReconciliation.error} title="Reconciliation failed" />
            )}
            <div className="grid-2">
              <Input
                label="Statement ID"
                placeholder="e.g. stmt-2026-q1"
                value={statementId}
                onChange={(e) => setStatementId(e.target.value)}
                error={formErrors.statementId}
                required
              />
              <Input
                label="Contract Code"
                placeholder="e.g. QS-2026-DEMO-01"
                value={contractCode}
                onChange={(e) => setContractCode(e.target.value)}
                error={formErrors.contractCode}
                required
              />
            </div>
            <div className="grid-2">
              <Input
                label="Resolution Date"
                type="date"
                value={resolutionDate}
                onChange={(e) => setResolutionDate(e.target.value)}
                error={formErrors.resolutionDate}
                required
              />
              <Input
                label="Rule Version ID (Optional)"
                placeholder="Leave blank for active"
                value={ruleVersionId}
                onChange={(e) => setRuleVersionId(e.target.value)}
              />
            </div>
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={runReconciliation.isPending}>
                Run Reconciliation
              </Button>
            </div>
          </form>
        </Card>

        <Card
          title="Fetch Reconciliation by ID"
          description="GET /v1/reconcile/{reconciliation_id} — uses stale-while-revalidate caching."
        >
          <form className="stack" onSubmit={handleLookup}>
            <Input
              label="Reconciliation ID"
              placeholder="e.g. recon-demo-2026-q1"
              value={lookupInput}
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
          {selectedResult.has_discrepancy ? (
            <div className="banner banner-danger" role="alert">
              <div className="stack-sm">
                <div className="row" style={{ gap: 8 }}>
                  <strong>Discrepancy Detected</strong>
                  <StatusBadge status={selectedResult.overcharge_paise > 0 ? 'overcharge' : 'under_accrual'} />
                  {selectedResult.is_synthetic_demo && <Badge tone="info">Synthetic Demo</Badge>}
                </div>
                <span>
                  {selectedResult.discrepancy_summary ??
                    'Stated statement values differ from deterministic treaty calculation.'}
                </span>
              </div>
              <Link
                to={`/exceptions?reconciliationId=${encodeURIComponent(selectedResult.id)}`}
                className="btn btn-secondary btn-sm"
              >
                Create Exception
              </Link>
            </div>
          ) : (
            <div className="banner banner-success" role="status">
              <span>
                <strong>Verified Match:</strong> All computed and stated values match exactly in
                integer paise.
              </span>
            </div>
          )}

          <Card
            title={`Comparison — ${selectedResult.statement_reference}`}
            description={`Contract ${selectedResult.contract_code} · Resolution date ${formatDate(selectedResult.resolution_date)} · Rule version ${selectedResult.rule_version_id ?? 'N/A'}`}
            actions={<StatusBadge status={selectedResult.status} />}
            noPadding
          >
            <Table
              caption="Computed vs stated comparison"
              columns={comparisonColumns}
              rows={selectedResult.comparisons}
              getRowKey={(row) => row.field}
            />
          </Card>

          <Card
            title="Clause & Addendum Citations"
            description="Expand each entry to inspect effective dates, resolution precedence rationale, and exact source excerpts."
          >
            <CitationList citations={selectedResult.citations} defaultExpandedFirst />
          </Card>
        </div>
      )}
    </div>
  )
}
