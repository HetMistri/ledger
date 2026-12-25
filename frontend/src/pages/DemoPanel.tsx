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
import { useRunReconciliation } from '../hooks/index.ts'
import {
  DEMO_CONTRACT_CODE,
  DEMO_RECONCILIATION_RESULT,
  DEMO_RULE_VERSION_ID,
  DEMO_STATEMENT,
} from '../lib/demoFixture.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type { ReconciliationMetricComparison } from '../types/api.ts'

export function DemoPanel() {
  const { demoLoaded, loadDemoFixture, clearWorkspace } = useWorkspace()
  const { pushToast } = useToast()
  const runReconciliation = useRunReconciliation()

  const handleLoadDemo = () => {
    loadDemoFixture()
    pushToast({
      tone: 'success',
      title: 'Synthetic demo scenario loaded',
      message: 'Statement, rules, reconciliation result, exception, and query draft are ready.',
    })
  }

  const handleRunLive = () => {
    runReconciliation.mutate(
      {
        statement_id: DEMO_STATEMENT.id,
        contract_code: DEMO_CONTRACT_CODE,
        resolution_date: DEMO_STATEMENT.period_end,
        rule_version_id: DEMO_RULE_VERSION_ID,
      },
      {
        onSuccess: (result) => {
          pushToast({
            tone: 'success',
            title: 'Live backend reconciliation completed',
            message: `Received reconciliation ${result.id} from API.`,
          })
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Live backend unavailable',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const comparisonColumns: TableColumn<ReconciliationMetricComparison>[] = [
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
          <MoneyAmount paise={row.stated_paise} showExactPaise />
          {row.stated_bps !== null && row.stated_bps !== undefined && (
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
          <div className="row" style={{ gap: 10 }}>
            <h1>Demo Mode</h1>
            <Badge tone="info">Synthetic Fixture</Badge>
          </div>
          <p className="page-subtitle">
            Reproduces the documented commission discrepancy scenario: 32.50% stated commission on
            ₹1,00,00,000.00 (10,000,000 INR) premium vs 30.00% contractually required rate →
            ₹2,50,000.00 (250,000 INR) overcharge with exact addendum citation.
          </p>
        </div>
        <div className="row">
          <Button variant="primary" onClick={handleLoadDemo}>
            {demoLoaded ? 'Reload Demo Statement' : 'Load Demo Statement'}
          </Button>
          <Button
            variant="secondary"
            loading={runReconciliation.isPending}
            onClick={handleRunLive}
          >
            Run via Live API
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
          <strong>Synthetic demo data (no PII):</strong> Values below are deterministic integer
          paise fixtures matching <code>README.md</code>, <code>docs/ARCHITECTURE.md</code>, and{' '}
          <code>docs/FRONTEND.md</code>. The live API button invokes{' '}
          <code>POST /v1/reconcile</code> so you can verify backend integration once Person D
          endpoints are active.
        </span>
      </div>

      {runReconciliation.isError && (
        <ErrorState
          error={runReconciliation.error}
          title="Live backend reconciliation could not complete"
        />
      )}

      <div className="grid-4">
        <div className="metric-tile">
          <span className="metric-label">Ceded Premium</span>
          <span className="metric-value">
            <MoneyAmount paise={DEMO_STATEMENT.premium_paise} />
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
            <strong>Discrepancy Flagged — Overcharge</strong>
            <StatusBadge status="failed" />
          </div>
          <span>{DEMO_RECONCILIATION_RESULT.discrepancy_summary}</span>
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
        description={`Statement ${DEMO_STATEMENT.statement_reference} · Contract ${DEMO_CONTRACT_CODE} · Cedant Ref ${DEMO_STATEMENT.cedant_reference}`}
        noPadding
      >
        <Table
          caption="Demo reconciliation comparison"
          columns={comparisonColumns}
          rows={DEMO_RECONCILIATION_RESULT.comparisons}
          getRowKey={(row) => row.field}
        />
      </Card>

      <Card
        title="Exact Overriding Clause & Addendum Citation"
        description="Shows why Addendum No. 2 (ADD-2026-02) overrides Base Treaty Article 7.1 (COMM-SLIDING-01 v1)."
      >
        <CitationList citations={DEMO_RECONCILIATION_RESULT.citations} defaultExpandedFirst />
      </Card>
    </div>
  )
}
