import { useState, type FormEvent } from 'react'
import { Link } from 'react-router'
import {
  Badge,
  Button,
  Card,
  EmptyState,
  ErrorState,
  Input,
  Modal,
  StatusBadge,
  Table,
  Textarea,
  useToast,
  type TableColumn,
} from '../components/index.ts'
import {
  useActivateRuleVersion,
  useCreateExtraction,
  useDecideExtractionApproval,
} from '../hooks/index.ts'
import { formatDate } from '../lib/format.ts'
import { useWorkspace } from '../lib/workspaceContext.ts'
import { MAX_ID_LENGTH, type ExtractionDraftRead, type RuleVersionRead } from '../types/api.ts'

export function RuleManagement() {
  const { extractions, ruleVersions, treaties } = useWorkspace()
  const { pushToast } = useToast()

  const createExtraction = useCreateExtraction()
  const decideApproval = useDecideExtractionApproval()
  const activateRuleVersion = useActivateRuleVersion()

  // POST /v1/rules/extractions (strict: raw_document_id, payload)
  const [rawDocumentId, setRawDocumentId] = useState(treaties[0]?.id ?? '')
  const [payloadText, setPayloadText] = useState(
    JSON.stringify(
      {
        contract_code: 'TL-DEMO-TREATY',
        draft_type: 'addendum',
        addendum_code: 'ADD-2026-02',
        target_clause_code: 'COMM-SLIDING-01',
        version: 2,
        effective_from: '2026-01-01',
        source_order: 1,
        content: { commission_bps: 3000 },
        source_text: 'Synthetic addendum: ceding commission is 30%.',
      },
      null,
      2,
    ),
  )
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  // Explicit confirmation modals
  const [versionToActivate, setVersionToActivate] = useState<string | null>(null)
  const [activateVersionInput, setActivateVersionInput] = useState('')
  const [draftDecisionTarget, setDraftDecisionTarget] = useState<{
    draft: ExtractionDraftRead
    decision: 'approve' | 'reject'
  } | null>(null)

  const handleCreateExtraction = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!rawDocumentId.trim()) {
      nextErrors.rawDocumentId = 'Raw document ID is required.'
    }

    let parsedPayload: Record<string, unknown> = {}
    try {
      const value = JSON.parse(payloadText)
      if (!value || typeof value !== 'object' || Array.isArray(value)) {
        nextErrors.payloadText = 'Payload must be a JSON object.'
      } else {
        parsedPayload = value as Record<string, unknown>
      }
    } catch {
      nextErrors.payloadText = 'Enter valid JSON syntax.'
    }

    setFormErrors(nextErrors)
    if (Object.keys(nextErrors).length > 0) return

    createExtraction.mutate(
      {
        raw_document_id: rawDocumentId.trim(),
        payload: parsedPayload,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Extraction draft created',
            message: `Draft ${created.id} entered pending review.`,
          })
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Failed to create extraction draft',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const confirmDraftDecision = () => {
    if (!draftDecisionTarget) return
    const { draft, decision } = draftDecisionTarget
    decideApproval.mutate(
      {
        extractionId: draft.id,
        decision: { decision },
      },
      {
        onSuccess: (res) => {
          pushToast({
            tone: 'success',
            title: res.status === 'approved' ? 'Draft approved' : 'Draft rejected',
            message: `Draft ${res.id} is now in terminal state "${res.status}".`,
          })
          setDraftDecisionTarget(null)
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Approval decision failed',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const confirmActivation = () => {
    if (!versionToActivate) return
    activateRuleVersion.mutate(versionToActivate, {
      onSuccess: (res) => {
        pushToast({
          tone: 'success',
          title: 'Rule version activated',
          message: `${res.contract_code} v${res.version_number} is now active.`,
        })
        setVersionToActivate(null)
      },
      onError: (err) => {
        pushToast({
          tone: 'error',
          title: 'Activation failed',
          message: err instanceof Error ? err.message : 'Request failed.',
        })
      },
    })
  }

  const handleActivateById = (event: FormEvent) => {
    event.preventDefault()
    const id = activateVersionInput.trim()
    if (!id) return
    setVersionToActivate(id)
  }

  const draftColumns: TableColumn<ExtractionDraftRead>[] = [
    {
      key: 'id',
      header: 'Draft',
      render: (row) => {
        const code = row.payload.addendum_code ?? row.payload.clause_code
        const clauseCode = typeof code === 'string' ? code : null
        const nodeKind =
          typeof row.payload.draft_type === 'string' ? row.payload.draft_type : 'draft'
        return (
          <div className="stack-sm" style={{ gap: 2 }}>
            <div className="row" style={{ gap: 6 }}>
              <Badge tone={nodeKind === 'addendum' ? 'info' : 'neutral'}>{nodeKind}</Badge>
              <strong className="mono">{clauseCode ?? row.id}</strong>
            </div>
            <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {row.id} · doc {row.raw_document_id}
            </span>
          </div>
        )
      },
    },
    {
      key: 'effective',
      header: 'Payload Summary',
      render: (row) => {
        const effFrom = typeof row.payload.effective_from === 'string' ? row.payload.effective_from : null
        const content = row.payload.content as Record<string, unknown> | undefined
        const rateBps =
          typeof content?.commission_bps === 'number' ? content.commission_bps : null
        return (
          <span className="tabular" style={{ fontSize: '0.8125rem' }}>
            {effFrom ? `from ${formatDate(effFrom)}` : '—'}
            {rateBps !== null ? ` · ${rateBps} bps` : ''}
          </span>
        )
      },
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'actions',
      header: 'Decision',
      align: 'right',
      render: (row) => {
        const versionId = row.rule_version_id
        const isActive = ruleVersions.some((v) => v.id === versionId && v.status === 'active')
        if (versionId && !isActive) {
          return (
            <Button size="sm" variant="primary" onClick={() => setVersionToActivate(versionId)}>
              Activate Rule…
            </Button>
          )
        }
        if (row.status !== 'pending') {
          return (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              Terminal state
            </span>
          )
        }
        return (
          <div className="row" style={{ justifyContent: 'flex-end', gap: 6 }}>
            <Button
              size="sm"
              variant="primary"
              onClick={() => setDraftDecisionTarget({ draft: row, decision: 'approve' })}
            >
              Approve
            </Button>
            <Button
              size="sm"
              variant="danger"
              onClick={() => setDraftDecisionTarget({ draft: row, decision: 'reject' })}
            >
              Reject
            </Button>
          </div>
        )
      },
    },
  ]

  const versionColumns: TableColumn<RuleVersionRead>[] = [
    {
      key: 'version',
      header: 'Rule Version',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <strong className="mono">
            {row.contract_code} · v{row.version_number}
          </strong>
          <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.id}
          </span>
        </div>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'activated',
      header: 'Activated At',
      render: (row) => (
        <span className="tabular">{row.activated_at ? formatDate(row.activated_at) : '—'}</span>
      ),
    },
    {
      key: 'actions',
      header: 'Activation',
      align: 'right',
      render: (row) => {
        if (row.status === 'active') {
          return (
            <span style={{ fontSize: '0.75rem', color: 'var(--status-success-text)' }}>
              Active
            </span>
          )
        }
        return (
          <Button size="sm" variant="primary" onClick={() => setVersionToActivate(row.id)}>
            Activate Version
          </Button>
        )
      },
    },
  ]

  return (
    <div className="stack" style={{ gap: 24 }}>
      <header className="page-header">
        <div>
          <h1>Rule Management</h1>
          <p className="page-subtitle">
            Human-in-the-loop approval gate (ADR-003). Draft decisions require the{' '}
            <code>analyst</code> role; rule version activation requires the <code>admin</code> role.
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Load Demo Rules
        </Link>
      </header>

      <div className="banner banner-warning" role="note">
        <span>
          <strong>Backend authority (ADR-003 &amp; ADR-006):</strong> The server enforces that all
          contained extraction drafts are approved before activation and rejects non-admin activation
          requests with HTTP <code>403</code>.
        </span>
      </div>

      <Card
        title="Rule Versions"
        description="POST /v1/rule-versions/{version_id}/activate — requires admin role & explicit confirmation."
        noPadding
      >
        {activateRuleVersion.isError && (
          <div style={{ padding: 16 }}>
            <ErrorState error={activateRuleVersion.error} title="Activation failed" />
          </div>
        )}
        {ruleVersions.length === 0 ? (
          <EmptyState
            title="No rule versions in this session"
            description="Load the synthetic demo scenario or trigger activation by version ID below."
          />
        ) : (
          <Table
            caption="Rule versions"
            columns={versionColumns}
            rows={ruleVersions}
            getRowKey={(row) => row.id}
          />
        )}
        <form
          onSubmit={handleActivateById}
          className="row"
          style={{
            padding: '12px 20px',
            borderTop: '1px solid var(--border-subtle)',
            background: 'var(--bg-subtle)',
            alignItems: 'flex-end',
          }}
        >
          <div style={{ flex: 1, minWidth: 220 }}>
            <Input
              label="Activate Rule Version by ID"
              placeholder="rule version UUID"
              value={activateVersionInput}
              maxLength={MAX_ID_LENGTH}
              onChange={(e) => setActivateVersionInput(e.target.value)}
            />
          </div>
          <Button type="submit" variant="secondary" disabled={!activateVersionInput.trim()}>
            Request Activation…
          </Button>
        </form>
      </Card>

      <Card
        title="Extraction Drafts"
        description="POST /v1/rules/approvals/{extraction_id} — body: { decision: 'approve' | 'reject' }."
        noPadding
      >
        {extractions.length === 0 ? (
          <EmptyState
            title="No extraction drafts in this session"
            description="Submit an extraction draft below or load the synthetic demo scenario."
          />
        ) : (
          <Table
            caption="Extraction drafts"
            columns={draftColumns}
            rows={extractions}
            getRowKey={(row) => row.id}
          />
        )}
      </Card>

      <Card
        title="Create Extraction Draft"
        description="POST /v1/rules/extractions — strict payload { raw_document_id, payload }."
      >
        <form className="stack" onSubmit={handleCreateExtraction} noValidate>
          {createExtraction.isError && (
            <ErrorState error={createExtraction.error} title="Draft creation failed" />
          )}
          <Input
            label="Raw Document ID"
            placeholder="e.g. raw-demo-treaty-001"
            value={rawDocumentId}
            maxLength={MAX_ID_LENGTH}
            onChange={(e) => setRawDocumentId(e.target.value)}
            error={formErrors.rawDocumentId}
            required
          />
          <Textarea
            label="Extraction Payload (JSON object)"
            value={payloadText}
            onChange={(e) => setPayloadText(e.target.value)}
            error={formErrors.payloadText}
            className="mono"
            required
          />
          <div className="row" style={{ justifyContent: 'flex-end' }}>
            <Button type="submit" variant="primary" loading={createExtraction.isPending}>
              Submit Extraction Draft
            </Button>
          </div>
        </form>
      </Card>

      <Modal
        open={Boolean(draftDecisionTarget)}
        title={
          draftDecisionTarget?.decision === 'approve'
            ? 'Approve Extraction Draft'
            : 'Reject Extraction Draft'
        }
        description="Draft approval and rejection are terminal transitions."
        onClose={() => setDraftDecisionTarget(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setDraftDecisionTarget(null)}>
              Cancel
            </Button>
            <Button
              variant={draftDecisionTarget?.decision === 'approve' ? 'primary' : 'danger'}
              loading={decideApproval.isPending}
              onClick={confirmDraftDecision}
            >
              {draftDecisionTarget?.decision === 'approve' ? 'Confirm Approve' : 'Confirm Reject'}
            </Button>
          </>
        }
      >
        {draftDecisionTarget && (
          <div className="stack">
            <p>
              Send{' '}
              <code>
                {'{ "decision": "' + draftDecisionTarget.decision + '" }'}
              </code>{' '}
              for draft <code className="mono">{draftDecisionTarget.draft.id}</code>?
            </p>
            {decideApproval.isError && (
              <ErrorState error={decideApproval.error} title="Decision failed" />
            )}
          </div>
        )}
      </Modal>

      <Modal
        open={Boolean(versionToActivate)}
        title="Confirm Rule Version Activation"
        description="Requires admin role. Backend validates that all contained drafts are approved."
        onClose={() => setVersionToActivate(null)}
        footer={
          <>
            <Button variant="secondary" onClick={() => setVersionToActivate(null)}>
              Cancel
            </Button>
            <Button
              variant="primary"
              loading={activateRuleVersion.isPending}
              onClick={confirmActivation}
            >
              Activate Rule Version
            </Button>
          </>
        }
      >
        {versionToActivate && (
          <div className="stack">
            <p>
              Explicitly activate rule version{' '}
              <strong className="mono">{versionToActivate}</strong>?
            </p>
            {activateRuleVersion.isError && (
              <ErrorState error={activateRuleVersion.error} title="Activation failed" />
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
