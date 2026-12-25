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
  StatusBadge,
  Table,
  Textarea,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import { useCreateException, useCreateQueryDraft } from '../hooks/index.ts'
import { parseRupeesToPaise } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import type { ExceptionRecord } from '../types/api.ts'

export function ExceptionsQueryDrafts() {
  const { exceptions, queryDrafts, reconciliations } = useWorkspace()
  const { pushToast } = useToast()
  const [searchParams] = useSearchParams()

  const createException = useCreateException()
  const createQueryDraft = useCreateQueryDraft()

  const initialReconId =
    searchParams.get('reconciliationId') ?? reconciliations[0]?.id ?? ''

  const [selectedExcId, setSelectedExcId] = useState<string | null>(exceptions[0]?.id ?? null)

  // Exception form
  const [reconciliationId, setReconciliationId] = useState(initialReconId)
  const [excType, setExcType] = useState('COMMISSION_OVERCHARGE')
  const [excDescription, setExcDescription] = useState('')
  const [excDiscrepancyRupees, setExcDiscrepancyRupees] = useState('')
  const [excErrors, setExcErrors] = useState<Record<string, string>>({})

  // Query draft form
  const [cedantReference, setCedantReference] = useState('')
  const [draftWording, setDraftWording] = useState('')
  const [qdErrors, setQdErrors] = useState<Record<string, string>>({})

  const selectedException =
    exceptions.find((e) => e.id === selectedExcId) ?? exceptions[0] ?? null

  const draftsForSelected = selectedException
    ? queryDrafts.filter((d) => d.exception_id === selectedException.id)
    : []

  const handleCreateException = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!reconciliationId.trim()) {
      nextErrors.reconciliationId = 'Reconciliation ID is required.'
    }
    if (!excType.trim()) nextErrors.excType = 'Exception type is required.'
    if (!excDescription.trim()) nextErrors.excDescription = 'Description is required.'

    let discrepancyPaise: number | undefined
    if (excDiscrepancyRupees.trim()) {
      const parsed = parseRupeesToPaise(excDiscrepancyRupees)
      if (parsed === null) {
        nextErrors.excDiscrepancyRupees = 'Enter a valid INR amount (max 2 decimal places).'
      } else {
        discrepancyPaise = parsed
      }
    }

    setExcErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    createException.mutate(
      {
        reconciliation_id: reconciliationId.trim(),
        type: excType.trim(),
        description: excDescription.trim(),
        discrepancy_paise: discrepancyPaise,
      },
      {
        onSuccess: (created) => {
          setSelectedExcId(created.id)
          pushToast({
            tone: 'success',
            title: 'Exception recorded',
            message: `Exception ${created.id} linked to ${created.reconciliation_id}.`,
          })
          setExcDescription('')
          setExcDiscrepancyRupees('')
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

  const handleCreateQueryDraft = (event: FormEvent) => {
    event.preventDefault()
    if (!selectedException) return
    const nextErrors: Record<string, string> = {}

    if (!cedantReference.trim()) {
      nextErrors.cedantReference = 'Non-personal cedant reference code is required.'
    }

    setQdErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    createQueryDraft.mutate(
      {
        exception_id: selectedException.id,
        cedant_reference: cedantReference.trim(),
        wording: draftWording.trim() || undefined,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Query draft created',
            message: `Draft ${created.id} ready for review.`,
          })
          setDraftWording('')
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to create query draft',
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

  const columns: TableColumn<ExceptionRecord>[] = [
    {
      key: 'id',
      header: 'Exception',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <strong className="mono">{row.type}</strong>
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.id} · Recon {row.reconciliation_id}
          </span>
        </div>
      ),
    },
    {
      key: 'statement',
      header: 'Statement',
      render: (row) => (
        <span className="mono">{row.statement_reference ?? '—'}</span>
      ),
    },
    {
      key: 'discrepancy',
      header: 'Discrepancy',
      align: 'right',
      render: (row) =>
        row.discrepancy_paise !== null && row.discrepancy_paise !== undefined ? (
          <MoneyAmount paise={row.discrepancy_paise} showSign />
        ) : (
          <span>—</span>
        ),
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
            Track reconciliation discrepancies and review formal query drafts addressed to a
            non-personal cedant reference code.
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Load Demo Exception
        </Link>
      </header>

      <div className="grid-2">
        <Card
          title="Exceptions"
          description="Select an exception row to inspect or create a formal query draft."
          noPadding
        >
          {exceptions.length === 0 ? (
            <EmptyState
              title="No exceptions recorded in this session"
              description="Create an exception from a reconciliation discrepancy or load the synthetic demo scenario."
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
          description="POST /v1/exceptions — opens an exception record for a discrepancy."
        >
          <form className="stack" onSubmit={handleCreateException} noValidate>
            {createException.isError && (
              <ErrorState error={createException.error} title="Exception creation failed" />
            )}
            <Input
              label="Reconciliation ID"
              placeholder="e.g. recon-demo-2026-q1"
              value={reconciliationId}
              onChange={(e) => setReconciliationId(e.target.value)}
              error={excErrors.reconciliationId}
              required
            />
            <div className="grid-2">
              <Input
                label="Exception Type"
                value={excType}
                onChange={(e) => setExcType(e.target.value)}
                error={excErrors.excType}
                required
              />
              <Input
                label="Discrepancy (INR, Optional)"
                inputMode="decimal"
                placeholder="250000.00"
                value={excDiscrepancyRupees}
                onChange={(e) => setExcDiscrepancyRupees(e.target.value)}
                error={excErrors.excDiscrepancyRupees}
              />
            </div>
            <Textarea
              label="Description"
              placeholder="Summarize the discrepancy and cite the relevant addendum."
              value={excDescription}
              onChange={(e) => setExcDescription(e.target.value)}
              error={excErrors.excDescription}
              required
            />
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <Button type="submit" variant="primary" loading={createException.isPending}>
                Create Exception
              </Button>
            </div>
          </form>
        </Card>
      </div>

      {selectedException && (
        <div className="stack" style={{ gap: 20 }}>
          <Card
            title={`Exception Detail — ${selectedException.type}`}
            description={`ID: ${selectedException.id} · Reconciliation: ${selectedException.reconciliation_id}`}
            actions={<StatusBadge status={selectedException.status} />}
          >
            <div className="stack">
              <p style={{ fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                {selectedException.description}
              </p>
              {selectedException.discrepancy_paise !== null &&
                selectedException.discrepancy_paise !== undefined && (
                  <div>
                    <span className="metric-label" style={{ display: 'block', marginBottom: 2 }}>
                      Discrepancy Amount
                    </span>
                    <MoneyAmount
                      paise={selectedException.discrepancy_paise}
                      showExactPaise
                      showSign
                    />
                  </div>
                )}
            </div>
          </Card>

          <Card
            title="Query Draft Wording"
            description="Formal query text prepared for review (legal wording requirements remain open in OPEN_QUESTIONS.md)."
          >
            {draftsForSelected.length === 0 ? (
              <EmptyState
                title="No query drafts for this exception yet"
                description="Generate a formal query draft below using POST /v1/query-drafts."
              />
            ) : (
              <div className="stack" style={{ gap: 20 }}>
                {draftsForSelected.map((draft) => (
                  <div key={draft.id} className="stack">
                    <div className="row-between">
                      <div className="row" style={{ gap: 8 }}>
                        <strong className="mono">{draft.id}</strong>
                        <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                          Cedant Ref: <code className="mono">{draft.cedant_reference}</code>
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
                    {draft.citations && draft.citations.length > 0 && (
                      <CitationList citations={draft.citations} />
                    )}
                  </div>
                ))}
              </div>
            )}
          </Card>

          <Card
            title="Draft New Query to Cedant"
            description="POST /v1/query-drafts — leave wording blank if the backend exception agent generates it."
          >
            <form className="stack" onSubmit={handleCreateQueryDraft} noValidate>
              {createQueryDraft.isError && (
                <ErrorState error={createQueryDraft.error} title="Query draft failed" />
              )}
              <Input
                label="Cedant Reference Code"
                placeholder="e.g. CED-SYNTH-001"
                value={cedantReference}
                onChange={(e) => setCedantReference(e.target.value)}
                error={qdErrors.cedantReference}
                hint="Non-personal identifier code only (no PII)."
                required
              />
              <Textarea
                label="Custom Wording (Optional)"
                placeholder="Leave blank to let the backend generate formal wording from citations."
                value={draftWording}
                onChange={(e) => setDraftWording(e.target.value)}
              />
              <div className="row" style={{ justifyContent: 'flex-end' }}>
                <Button type="submit" variant="primary" loading={createQueryDraft.isPending}>
                  Create Query Draft
                </Button>
              </div>
            </form>
          </Card>
        </div>
      )}
    </div>
  )
}
