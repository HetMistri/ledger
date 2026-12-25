import { Link } from 'react-router'
import {
  Badge,
  Button,
  Card,
  CitationList,
  ErrorState,
  MoneyAmount,
  MoneyDifference,
  PercentText,
  StatusBadge,
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useCreateStatement, useRunReconciliation } from '../hooks/index.ts'
import {
  DEMO_CONTRACT_CODE,
  DEMO_RECONCILIATION_RESULT,
  DEMO_STATEMENT,
  DEMO_STATEMENT_DOCUMENT,
} from '../lib/demoFixture.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'

interface DemoComparisonRow {
  field: string
  label: string
  computed_paise: number
  stated_paise: number
  difference_paise: number
  computed_bps: number | null
  stated_bps: number | null
  difference_bps: number | null
}

const DEMO_COMPARISON_ROWS: DemoComparisonRow[] = [
  {
    field: 'premium',
    label: 'Ceded Premium',
    computed_paise: 1_000_000_000,
    stated_paise: 1_000_000_000,
    difference_paise: 0,
    computed_bps: null,
    stated_bps: null,
    difference_bps: null,
  },
  {
    field: 'loss',
    label: 'Incurred Loss',
    computed_paise: 150_000_000,
    stated_paise: 150_000_000,
    difference_paise: 0,
    computed_bps: 1500,
    stated_bps: 1500,
    difference_bps: 0,
  },
  {
    field: 'commission',
    label: 'Ceding Commission',
    computed_paise: 300_000_000,
    stated_paise: 325_000_000,
    difference_paise: 25_000_000,
    computed_bps: 3000,
    stated_bps: 3250,
    difference_bps: 250,
  },
]

export function DemoPanel() {
  const { demoLoaded, loadDemoFixture, clearWorkspace } = useWorkspace()
  const { pushToast } = useToast()
  const createStatement = useCreateStatement()
  const runReconciliation = useRunReconciliation()

  const handleLoadDemo = () => {
    loadDemoFixture()
    pushToast({
      tone: 'success',
      title: 'Synthetic demo scenario loaded',
      message: 'Matches Person A demo_overcharge.json and ADR-006 response shapes.',
    })
  }

  const handleIngestLive = () => {
    createStatement.mutate(DEMO_STATEMENT_DOCUMENT, {
      onSuccess: (created) => {
        pushToast({
          tone: 'success',
          title: 'Demo statement ingested on live backend',
          message: `POST /v1/statements returned ${created.id} (${created.statement_ref}).`,
        })
      },
      onError: (err) => {
        pushToast({
          tone: 'error',
          title: 'Live ingest failed',
          message: err instanceof Error ? err.message : 'Request failed.',
        })
      },
    })
  }

  // Only a statement the server has actually stored can be reconciled.
  const liveStatementId = createStatement.data?.id

  const handleRunLiveReconcile = () => {
    if (!liveStatementId) return
    runReconciliation.mutate(
      {
        statement_id: liveStatementId,
        resolution_date: DEMO_STATEMENT.period_end,
      },
      {
        onSuccess: (result) => {
          pushToast({
            tone: 'success',
            title: 'Live backend reconciliation completed',
            message: `${result.id}: ${result.status.replaceAll('_', ' ')}.`,
          })
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Live reconcile unavailable',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const comparisonColumns: TableColumn<DemoComparisonRow>[] = [
    {
      key: 'metric',
      header: 'Metric',
      render: (row) => <strong>{row.label}</strong>,
    },
    {
      key: 'computed',
      header: 'Computed (Treaty)',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyAmount paise={row.computed_paise} showExactPaise />
          {row.computed_bps !== null && (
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
          <MoneyAmount paise={row.stated_paise} showExactPaise />
          {row.stated_bps !== null && (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <PercentText bps={row.stated_bps} />
            </span>
          )}
        </div>
      ),
    },
    {
      key: 'diff',
      header: 'Difference (Stated − Computed)',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyDifference differencePaise={row.difference_paise} />
          {row.difference_bps !== null && (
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
          <div className="row" style={{ gap: 10 }}>
            <h1>Demo Mode</h1>
            <Badge tone="info">Synthetic Fixture</Badge>
          </div>
          <p className="page-subtitle">
            Matches Person A&apos;s <code>demo_overcharge.json</code> (<code>DEMO-2026-Q1</code> /{' '}
            <code>TL-DEMO-TREATY</code>): 32.50% stated commission on ₹1,00,00,000.00 premium vs
            30.00% required → ₹2,50,000.00 (25,000,000 paise) overcharge with citation.
          </p>
        </div>
        <div className="row">
          <Button variant="primary" onClick={handleLoadDemo}>
            {demoLoaded ? 'Reload Demo Scenario' : 'Load Demo Statement'}
          </Button>
          <Button
            variant="secondary"
            loading={createStatement.isPending}
            onClick={handleIngestLive}
          >
            Ingest to Live API
          </Button>
          <Button
            variant="secondary"
            loading={runReconciliation.isPending}
            onClick={handleRunLiveReconcile}
            disabled={!liveStatementId}
          >
            Reconcile via Live API
          </Button>
          {demoLoaded && (
            <Button variant="ghost" onClick={clearWorkspace}>
              Clear Session
            </Button>
          )}
        </div>
      </header>

      <div className="banner banner-info" role="note">
        <span>
          <strong>Aligned with ADR-006 &amp; Person A:</strong> <code>Ingest to Live API</code>{' '}
          calls <code>POST /v1/statements</code> directly; <code>Reconcile via Live API</code>{' '}
          calls <code>POST /v1/reconcile</code> on the ingested statement, using the rules that are
          active on the server.
        </span>
      </div>

      {createStatement.isError && (
        <ErrorState error={createStatement.error} title="Live statement ingest failed" />
      )}
      {runReconciliation.isError && (
        <ErrorState error={runReconciliation.error} title="Live reconciliation failed" />
      )}

      <div className="grid-4">
        <div className="metric-tile">
          <span className="metric-label">Ceded Premium</span>
          <span className="metric-value">
            <MoneyAmount paise={1_000_000_000} />
          </span>
          <span className="metric-meta mono">1,000,000,000 paise</span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Stated Commission</span>
          <span className="metric-value">
            <PercentText bps={3250} />
          </span>
          <span className="metric-meta">
            <MoneyAmount paise={325_000_000} /> (325,000,000 paise)
          </span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Computed Required</span>
          <span className="metric-value">
            <PercentText bps={3000} />
          </span>
          <span className="metric-meta">
            <MoneyAmount paise={300_000_000} /> (300,000,000 paise)
          </span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Discrepancy Flag</span>
          <span className="metric-value diff-overcharge">
            <MoneyAmount paise={25_000_000} showSign />
          </span>
          <span className="metric-meta">
            <StatusBadge status="overcharge" /> (+2.50% / 250 bps)
          </span>
        </div>
      </div>

      <div className="banner banner-danger" role="alert">
        <div className="stack-sm">
          <div className="row" style={{ gap: 8 }}>
            <strong>Discrepancy Flagged — Commission Overcharge</strong>
            <StatusBadge status="failed" />
          </div>
          <span>{String(DEMO_RECONCILIATION_RESULT.discrepancies[0]?.summary ?? '')}</span>
        </div>
        <div className="row">
          <Link to="/reconciliation" className="btn btn-secondary btn-sm">
            View Full Result
          </Link>
          <Link to="/exceptions" className="btn btn-secondary btn-sm">
            View Query Draft
          </Link>
        </div>
      </div>

      <Card
        title="Demo Statement Breakdown"
        description={`Statement ${DEMO_STATEMENT.statement_ref} · Contract ${DEMO_CONTRACT_CODE} · Cedant Ref ${DEMO_STATEMENT.cedant_ref}`}
        noPadding
      >
        <Table
          caption="Demo reconciliation comparison"
          columns={comparisonColumns}
          rows={DEMO_COMPARISON_ROWS}
          getRowKey={(row) => row.field}
        />
      </Card>

      <Card
        title="Overriding Clause & Addendum Citations"
        description="Cites Addendum ADD-2026-02 overriding base clause COMM-SLIDING-01."
      >
        <CitationList citations={DEMO_RECONCILIATION_RESULT.citations} defaultExpandedFirst />
      </Card>
    </div>
  )
}
