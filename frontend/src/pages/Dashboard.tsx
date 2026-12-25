import { useRef, useState, type FormEvent } from 'react'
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
  Table,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useCreateStatement, useCreateTreaty } from '../hooks/index.ts'
import { formatDate, parsePercentToBps, parseRupeesToPaise } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type { RawDocumentRead, StatementLine, StatementRead } from '../types/api.ts'

function getLine(statement: StatementRead, lineType: StatementLine['line_type']): StatementLine | undefined {
  return statement.lines.find((line) => line.line_type === lineType)
}

export function Dashboard() {
  const { treaties, statements, extractions, reconciliations, exceptions } = useWorkspace()
  const { pushToast } = useToast()

  const createTreaty = useCreateTreaty()
  const createStatement = useCreateStatement()

  // Treaty upload state (POST /v1/treaties?filename=... raw octet-stream)
  const fileInputRef = useRef<HTMLInputElement | null>(null)
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [treatyFilename, setTreatyFilename] = useState('')
  const [treatyErrors, setTreatyErrors] = useState<Record<string, string>>({})

  // Statement form state (POST /v1/statements strict StatementDocument JSON)
  const [contractCode, setContractCode] = useState('')
  const [statementRef, setStatementRef] = useState('')
  const [cedantRef, setCedantRef] = useState('')
  const [periodStart, setPeriodStart] = useState('')
  const [periodEnd, setPeriodEnd] = useState('')
  const [premiumRupees, setPremiumRupees] = useState('')
  const [lossRupees, setLossRupees] = useState('')
  const [commissionRupees, setCommissionRupees] = useState('')
  const [commissionPercent, setCommissionPercent] = useState('')
  const [stmtErrors, setStmtErrors] = useState<Record<string, string>>({})

  const pendingDrafts = extractions.filter((d) => d.status === 'pending').length
  const discrepancies = reconciliations.filter((r) => r.discrepancies.length > 0).length

  const handleTreatySubmit = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!selectedFile) {
      nextErrors.file = 'Select a treaty PDF or text file to upload.'
    }
    const resolvedName = (treatyFilename.trim() || selectedFile?.name || '').trim()
    if (!resolvedName) {
      nextErrors.filename = 'Filename is required.'
    }

    setTreatyErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0 || !selectedFile) return

    createTreaty.mutate(
      {
        filename: resolvedName,
        content: selectedFile,
        contentType: 'application/octet-stream',
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Treaty uploaded',
            message: `Stored raw document ${created.id} (sha256: ${created.sha256.slice(0, 12)}…).`,
          })
          setSelectedFile(null)
          setTreatyFilename('')
          if (fileInputRef.current) {
            fileInputRef.current.value = ''
          }
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to upload treaty',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const handleStatementSubmit = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!contractCode.trim()) nextErrors.contractCode = 'Contract code is required.'
    if (!statementRef.trim()) nextErrors.statementRef = 'Statement reference is required.'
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

    const lines: StatementLine[] = [
      {
        line_type: 'premium',
        amount_paise: premiumPaise,
        rate_bps: null,
        description: `Written premium (${premiumRupees.trim()} INR)`,
      },
      {
        line_type: 'loss',
        amount_paise: lossPaise,
        rate_bps: null,
        description: `Incurred loss (${lossRupees.trim()} INR)`,
      },
      {
        line_type: 'commission',
        amount_paise: commPaise,
        rate_bps: commBps,
        description: commBps !== null ? `Stated commission (${commissionPercent.trim()}%)` : 'Stated commission',
      },
    ]

    createStatement.mutate(
      {
        statement_ref: statementRef.trim(),
        contract_code: contractCode.trim(),
        period_start: periodStart,
        period_end: periodEnd,
        currency: 'INR',
        cedant_ref: cedantRef.trim(),
        lines,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Statement ingested',
            message: `Ingested ${created.statement_ref} (${created.id}).`,
          })
          setContractCode('')
          setStatementRef('')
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

  const treatyColumns: TableColumn<RawDocumentRead>[] = [
    {
      key: 'id',
      header: 'Document ID',
      render: (row) => <strong className="mono">{row.id}</strong>,
    },
    {
      key: 'source',
      header: 'Source Kind',
      render: (row) => <Badge tone="neutral">{row.source_kind}</Badge>,
    },
    {
      key: 'type',
      header: 'Content Type',
      render: (row) => <span className="mono">{row.content_type}</span>,
    },
    {
      key: 'size',
      header: 'Size (bytes)',
      align: 'right',
      render: (row) => <span className="tabular">{row.size_bytes.toLocaleString()}</span>,
    },
    {
      key: 'sha256',
      header: 'SHA-256',
      render: (row) => (
        <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
          {row.sha256.slice(0, 16)}…
        </span>
      ),
    },
  ]

  const statementColumns: TableColumn<StatementRead>[] = [
    {
      key: 'ref',
      header: 'Statement',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <strong className="mono">{row.statement_ref}</strong>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.contract_code} · {row.cedant_ref}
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
      render: (row) => {
        const line = getLine(row, 'premium')
        return line ? <MoneyAmount paise={line.amount_paise} currency={row.currency} /> : <span>—</span>
      },
    },
    {
      key: 'commission',
      header: 'Stated Commission',
      align: 'right',
      render: (row) => {
        const line = getLine(row, 'commission')
        if (!line) return <span>—</span>
        return (
          <div className="stack-sm" style={{ gap: 1, alignItems: 'flex-end' }}>
            <MoneyAmount paise={line.amount_paise} currency={row.currency} />
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              <PercentText bps={line.rate_bps} />
            </span>
          </div>
        )
      },
    },
  ]

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Dashboard &amp; Ingestion</h1>
          <p className="page-subtitle">
            Upload treaty files and ingest quarterly cedant statements aligned with accepted ADR-006
            and Person A&apos;s strict integer-paise <code>StatementDocument</code> schema.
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
          <span className="metric-meta">Uploaded via POST /v1/treaties</span>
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
          title="Upload Treaty File"
          description="POST /v1/treaties?filename=… — sends raw application/octet-stream bytes per ADR-006."
        >
          <form className="stack" onSubmit={handleTreatySubmit} noValidate>
            {createTreaty.isError && (
              <ErrorState error={createTreaty.error} title="Treaty upload failed" />
            )}
            <div className="field">
              <label className="field-label" htmlFor="treaty-file-input">
                Treaty File (PDF / Text)
              </label>
              <input
                ref={fileInputRef}
                id="treaty-file-input"
                type="file"
                className="input"
                style={{ paddingTop: 7 }}
                aria-invalid={treatyErrors.file ? 'true' : undefined}
                onChange={(e) => {
                  const file = e.target.files?.[0] ?? null
                  setSelectedFile(file)
                  if (file && !treatyFilename) {
                    setTreatyFilename(file.name)
                  }
                }}
              />
              {treatyErrors.file ? (
                <span className="field-error" role="alert">
                  {treatyErrors.file}
                </span>
              ) : (
                <span className="field-hint">
                  Backend validates filename safety, magic bytes, and size limits.
                </span>
              )}
            </div>
            <Input
              label="Filename (Query Parameter)"
              placeholder="e.g. treaty-addendum-2.pdf"
              value={treatyFilename}
              onChange={(e) => setTreatyFilename(e.target.value)}
              error={treatyErrors.filename}
              required
            />
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={createTreaty.isPending}>
                Upload Treaty
              </Button>
            </div>
          </form>
        </Card>

        <Card
          title="Ingest Statement"
          description="POST /v1/statements — strict StatementDocument JSON; rupee inputs become integer paise."
        >
          <form className="stack" onSubmit={handleStatementSubmit} noValidate>
            {createStatement.isError && (
              <ErrorState error={createStatement.error} title="Statement ingestion failed" />
            )}
            <div className="grid-2">
              <Input
                label="Contract Code"
                placeholder="e.g. TL-DEMO-TREATY"
                value={contractCode}
                onChange={(e) => setContractCode(e.target.value)}
                error={stmtErrors.contractCode}
                required
              />
              <Input
                label="Statement Reference"
                placeholder="e.g. DEMO-2026-Q1"
                value={statementRef}
                onChange={(e) => setStatementRef(e.target.value)}
                error={stmtErrors.statementRef}
                required
              />
            </div>
            <Input
              label="Cedant Reference Code"
              placeholder="e.g. CEDANT-DEMO-001"
              value={cedantRef}
              onChange={(e) => setCedantRef(e.target.value)}
              error={stmtErrors.cedantRef}
              hint="Non-personal identifier code only (no PII)."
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
                placeholder="1500000.00"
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
                label="Commission Rate % (Optional)"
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
          <strong>Session list scope (ADR-006):</strong> Only the 9 documented endpoints are
          exposed by the backend; list GET endpoints are deferred. Tables below display records
          submitted or loaded from Demo Mode during this session.
        </span>
      </div>

      <div className="grid-2">
        <Card title="Recent Treaty Documents" noPadding>
          {treaties.length === 0 ? (
            <EmptyState
              title="No treaty documents uploaded"
              description="Upload a treaty file above or load the synthetic demo scenario."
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
              title="No statements ingested"
              description="Ingest a statement above or load Person A's synthetic demo scenario."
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
