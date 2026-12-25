import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Input,
  MoneyAmount,
  PercentText,
  Select,
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useCreateStatement, useCreateTreaty } from '../hooks/index.ts'
import { formatDate, parsePercentToBps, parseRupeesToPaise } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type { StatementResponse, TreatyResponse, TreatySourceKind } from '../types/api.ts'

export function Dashboard() {
  const { treaties, statements, extractions, reconciliations, exceptions } = useWorkspace()
  const { pushToast } = useToast()

  const createTreaty = useCreateTreaty()
  const createStatement = useCreateStatement()

  // Treaty form state
  const [contractCode, setContractCode] = useState('')
  const [source, setSource] = useState<TreatySourceKind>('edgar_reference')
  const [sourceRef, setSourceRef] = useState('')
  const [effectiveFrom, setEffectiveFrom] = useState('')
  const [effectiveTo, setEffectiveTo] = useState('')
  const [treatyErrors, setTreatyErrors] = useState<Record<string, string>>({})

  // Statement form state
  const [stmtContractCode, setStmtContractCode] = useState('')
  const [stmtRef, setStmtRef] = useState('')
  const [cedantRef, setCedantRef] = useState('')
  const [periodStart, setPeriodStart] = useState('')
  const [periodEnd, setPeriodEnd] = useState('')
  const [premiumRupees, setPremiumRupees] = useState('')
  const [lossRupees, setLossRupees] = useState('')
  const [commissionRupees, setCommissionRupees] = useState('')
  const [commissionPercent, setCommissionPercent] = useState('')
  const [stmtErrors, setStmtErrors] = useState<Record<string, string>>({})

  const pendingDrafts = extractions.filter((d) => d.status === 'pending').length
  const discrepancies = reconciliations.filter((r) => r.has_discrepancy).length

  const handleTreatySubmit = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!contractCode.trim()) nextErrors.contractCode = 'Contract code is required.'
    if (!sourceRef.trim()) nextErrors.sourceRef = 'Source reference is required.'
    if (!effectiveFrom) nextErrors.effectiveFrom = 'Effective start date is required.'
    if (effectiveTo && effectiveFrom && effectiveTo < effectiveFrom) {
      nextErrors.effectiveTo = 'End date cannot precede effective start date.'
    }

    setTreatyErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    createTreaty.mutate(
      {
        contract_code: contractCode.trim(),
        source,
        source_reference: sourceRef.trim(),
        effective_from: effectiveFrom,
        effective_to: effectiveTo || null,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Treaty registered',
            message: `Saved ${created.contract_code} (${created.id}).`,
          })
          setContractCode('')
          setSourceRef('')
          setEffectiveFrom('')
          setEffectiveTo('')
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to register treaty',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const handleStatementSubmit = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!stmtContractCode.trim()) nextErrors.stmtContractCode = 'Contract code is required.'
    if (!stmtRef.trim()) nextErrors.stmtRef = 'Statement reference is required.'
    if (!cedantRef.trim()) {
      nextErrors.cedantRef = 'Non-personal cedant reference code is required.'
    }
    if (!periodStart) nextErrors.periodStart = 'Period start date is required.'
    if (!periodEnd) nextErrors.periodEnd = 'Period end date is required.'
    if (periodStart && periodEnd && periodEnd < periodStart) {
      nextErrors.periodEnd = 'Period end date cannot precede period start date.'
    }

    const premiumPaise = parseRupeesToPaise(premiumRupees)
    if (premiumPaise === null || premiumPaise < 0) {
      nextErrors.premiumRupees = 'Enter a non-negative INR amount (max 2 decimal places).'
    }

    const lossPaise = parseRupeesToPaise(lossRupees)
    if (lossPaise === null || lossPaise < 0) {
      nextErrors.lossRupees = 'Enter a non-negative INR amount (max 2 decimal places).'
    }

    const commPaise = parseRupeesToPaise(commissionRupees)
    if (commPaise === null || commPaise < 0) {
      nextErrors.commissionRupees = 'Enter a non-negative INR amount (max 2 decimal places).'
    }

    let commBps: number | null = null
    if (commissionPercent.trim()) {
      commBps = parsePercentToBps(commissionPercent)
      if (commBps === null || commBps < 0 || commBps > 10000) {
        nextErrors.commissionPercent = 'Enter a rate between 0 and 100 (max 2 decimal places).'
      }
    }

    setStmtErrors(nextErrors)
    if (
      Object.keys(nextErrors).length > 0 ||
      premiumPaise === null ||
      lossPaise === null ||
      commPaise === null
    ) {
      return
    }

    createStatement.mutate(
      {
        contract_code: stmtContractCode.trim(),
        statement_reference: stmtRef.trim(),
        cedant_reference: cedantRef.trim(),
        period_start: periodStart,
        period_end: periodEnd,
        currency: 'INR',
        premium_paise: premiumPaise,
        loss_paise: lossPaise,
        stated_commission_paise: commPaise,
        stated_commission_bps: commBps,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Statement ingested',
            message: `Ingested ${created.statement_reference} (${created.id}).`,
          })
          setStmtContractCode('')
          setStmtRef('')
          setCedantRef('')
          setPeriodStart('')
          setPeriodEnd('')
          setPremiumRupees('')
          setLossRupees('')
          setCommissionRupees('')
          setCommissionPercent('')
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to ingest statement',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const treatyColumns: TableColumn<TreatyResponse>[] = [
    {
      key: 'contract',
      header: 'Contract Code',
      render: (row) => <strong className="mono">{row.contract_code}</strong>,
    },
    {
      key: 'source',
      header: 'Source',
      render: (row) => <Badge tone="neutral">{row.source.replaceAll('_', ' ')}</Badge>,
    },
    {
      key: 'reference',
      header: 'Reference',
      render: (row) => <span className="mono">{row.source_reference}</span>,
    },
    {
      key: 'effective',
      header: 'Effective Window',
      render: (row) => (
        <span className="tabular">
          {formatDate(row.effective_from)} → {formatDate(row.effective_to)}
        </span>
      ),
    },
    {
      key: 'checksum',
      header: 'Checksum',
      render: (row) => (
        <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {row.checksum.slice(0, 18)}
        </span>
      ),
    },
  ]

  const statementColumns: TableColumn<StatementResponse>[] = [
    {
      key: 'ref',
      header: 'Statement',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <strong className="mono">{row.statement_reference}</strong>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.contract_code} · {row.cedant_reference}
          </span>
        </div>
      ),
    },
    {
      key: 'period',
      header: 'Period',
      render: (row) => (
        <span className="tabular">
          {formatDate(row.period_start)} → {formatDate(row.period_end)}
        </span>
      ),
    },
    {
      key: 'premium',
      header: 'Premium (INR)',
      align: 'right',
      render: (row) => <MoneyAmount paise={row.premium_paise} currency={row.currency} />,
    },
    {
      key: 'commission',
      header: 'Stated Commission',
      align: 'right',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
          <MoneyAmount paise={row.stated_commission_paise} currency={row.currency} />
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            <PercentText bps={row.stated_commission_bps} />
          </span>
        </div>
      ),
    },
  ]

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Dashboard &amp; Ingestion</h1>
          <p className="page-subtitle">
            Register reinsurance treaties and ingest quarterly cedant statements as integer paise
            (INR). No personal information is collected or displayed.
          </p>
        </div>
        <div className="row">
          <Link to="/demo" className="btn btn-secondary">
            Open Demo Mode
          </Link>
        </div>
      </header>

      <div className="grid-4" aria-label="Session summary metrics">
        <div className="metric-tile">
          <span className="metric-label">Treaties (Session)</span>
          <span className="metric-value">{treaties.length}</span>
          <span className="metric-meta">Registered via POST /v1/treaties</span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Statements (Session)</span>
          <span className="metric-value">{statements.length}</span>
          <span className="metric-meta">Ingested via POST /v1/statements</span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Pending Drafts</span>
          <span className="metric-value">{pendingDrafts}</span>
          <span className="metric-meta">
            <Link to="/rules">Review approval gate</Link>
          </span>
        </div>
        <div className="metric-tile">
          <span className="metric-label">Discrepancies</span>
          <span className="metric-value">{discrepancies}</span>
          <span className="metric-meta">
            {exceptions.length} exception{exceptions.length === 1 ? '' : 's'} tracked
          </span>
        </div>
      </div>

      <div className="grid-2">
        <Card
          title="Register Treaty"
          description="POST /v1/treaties — stores raw document reference with checksum and effective dates."
        >
          <form className="stack" onSubmit={handleTreatySubmit} noValidate>
            {createTreaty.isError && (
              <ErrorState error={createTreaty.error} title="Treaty registration failed" />
            )}
            <Input
              label="Contract Code"
              placeholder="e.g. QS-2026-TREATY-01"
              value={contractCode}
              onChange={(e) => setContractCode(e.target.value)}
              error={treatyErrors.contractCode}
              required
            />
            <Select
              label="Source Type"
              value={source}
              onChange={(e) => setSource(e.target.value as TreatySourceKind)}
            >
              <option value="edgar_reference">EDGAR reference</option>
              <option value="file_upload">Treaty file reference</option>
              <option value="inline_json">Inline JSON</option>
            </Select>
            <Input
              label="Source Reference"
              placeholder="e.g. edgar://0001234567/2026-ex10-1"
              value={sourceRef}
              onChange={(e) => setSourceRef(e.target.value)}
              error={treatyErrors.sourceRef}
              required
            />
            <div className="grid-2">
              <Input
                label="Effective From"
                type="date"
                value={effectiveFrom}
                onChange={(e) => setEffectiveFrom(e.target.value)}
                error={treatyErrors.effectiveFrom}
                required
              />
              <Input
                label="Effective To (Optional)"
                type="date"
                value={effectiveTo}
                onChange={(e) => setEffectiveTo(e.target.value)}
                error={treatyErrors.effectiveTo}
                hint="Leave blank if open-ended."
              />
            </div>
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={createTreaty.isPending}>
                Register Treaty
              </Button>
            </div>
          </form>
        </Card>

        <Card
          title="Ingest Statement"
          description="POST /v1/statements — rupee inputs are converted cleanly to integer paise with no floats."
        >
          <form className="stack" onSubmit={handleStatementSubmit} noValidate>
            {createStatement.isError && (
              <ErrorState error={createStatement.error} title="Statement ingestion failed" />
            )}
            <div className="grid-2">
              <Input
                label="Contract Code"
                placeholder="e.g. QS-2026-TREATY-01"
                value={stmtContractCode}
                onChange={(e) => setStmtContractCode(e.target.value)}
                error={stmtErrors.stmtContractCode}
                required
              />
              <Input
                label="Statement Reference"
                placeholder="e.g. STMT-2026-Q1"
                value={stmtRef}
                onChange={(e) => setStmtRef(e.target.value)}
                error={stmtErrors.stmtRef}
                required
              />
            </div>
            <Input
              label="Cedant Reference Code"
              placeholder="e.g. CED-SYNTH-001"
              value={cedantRef}
              onChange={(e) => setCedantRef(e.target.value)}
              error={stmtErrors.cedantRef}
              hint="Use a non-personal identifier code only (no names or contact info)."
              required
            />
            <div className="grid-2">
              <Input
                label="Period Start"
                type="date"
                value={periodStart}
                onChange={(e) => setPeriodStart(e.target.value)}
                error={stmtErrors.periodStart}
                required
              />
              <Input
                label="Period End"
                type="date"
                value={periodEnd}
                onChange={(e) => setPeriodEnd(e.target.value)}
                error={stmtErrors.periodEnd}
                required
              />
            </div>
            <div className="grid-2">
              <Input
                label="Premium (INR)"
                inputMode="decimal"
                placeholder="10000000.00"
                value={premiumRupees}
                onChange={(e) => setPremiumRupees(e.target.value)}
                error={stmtErrors.premiumRupees}
                required
              />
              <Input
                label="Incurred Loss (INR)"
                inputMode="decimal"
                placeholder="6200000.00"
                value={lossRupees}
                onChange={(e) => setLossRupees(e.target.value)}
                error={stmtErrors.lossRupees}
                required
              />
            </div>
            <div className="grid-2">
              <Input
                label="Stated Commission (INR)"
                inputMode="decimal"
                placeholder="3250000.00"
                value={commissionRupees}
                onChange={(e) => setCommissionRupees(e.target.value)}
                error={stmtErrors.commissionRupees}
                required
              />
              <Input
                label="Stated Commission % (Optional)"
                inputMode="decimal"
                placeholder="32.50"
                value={commissionPercent}
                onChange={(e) => setCommissionPercent(e.target.value)}
                error={stmtErrors.commissionPercent}
                hint="Stored as integer basis points (bps)."
              />
            </div>
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={createStatement.isPending}>
                Ingest Statement
              </Button>
            </div>
          </form>
        </Card>
      </div>

      <div className="banner banner-info" role="note">
        <span>
          <strong>Session list scope:</strong> Only the 9 documented write/lookup endpoints exist in
          the current API contract (list GET endpoints are open in{' '}
          <code>docs/OPEN_QUESTIONS.md</code>). Recent lists below reflect records submitted or
          loaded from Demo Mode in this browser session.
        </span>
      </div>

      <div className="grid-2">
        <Card title="Recent Treaties" noPadding>
          {treaties.length === 0 ? (
            <EmptyState
              title="No treaties registered in this session"
              description="Register a treaty above to inspect its contract code, effective period, and checksum."
            />
          ) : (
            <Table
              caption="Recent treaties"
              columns={treatyColumns}
              rows={treaties}
              getRowKey={(row) => row.id}
            />
          )}
        </Card>

        <Card title="Recent Statements" noPadding>
          {statements.length === 0 ? (
            <EmptyState
              title="No statements ingested in this session"
              description="Ingest a statement above or load the synthetic demo scenario from Demo Mode."
              action={
                <Link to="/demo" className="btn btn-secondary btn-sm">
                  Load Demo Scenario
                </Link>
              }
            />
          ) : (
            <Table
              caption="Recent statements"
              columns={statementColumns}
              rows={statements}
              getRowKey={(row) => row.id}
            />
          )}
        </Card>
      </div>
    </div>
  )
}
