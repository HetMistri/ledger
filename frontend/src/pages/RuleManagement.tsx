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
  Select,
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
import type { ExtractionDraft, RuleVersion } from '../types/api.ts'

export function RuleManagement() {
  const { extractions, ruleVersions } = useWorkspace()
  const { pushToast } = useToast()

  const createExtraction = useCreateExtraction()
  const decideApproval = useDecideExtractionApproval()
  const activateRuleVersion = useActivateRuleVersion()

  // Create extraction draft form
  const [contractCode, setContractCode] = useState('')
  const [documentId, setDocumentId] = useState('')
  const [ruleVersionId, setRuleVersionId] = useState('')
  const [nodeKind, setNodeKind] = useState<'clause' | 'addendum' | 'statement'>('addendum')
  const [clauseCode, setClauseCode] = useState('')
  const [targetClauseCode, setTargetClauseCode] = useState('')
  const [effectiveFrom, setEffectiveFrom] = useState('')
  const [effectiveTo, setEffectiveTo] = useState('')
  const [payloadText, setPayloadText] = useState('{\n  "override_commission_bps": 3000\n}')
  const [formErrors, setFormErrors] = useState<Record<string, string>>({})

  // Explicit confirmation modals
  const [versionToActivate, setVersionToActivate] = useState<RuleVersion | null>(null)
  const [draftDecisionTarget, setDraftDecisionTarget] = useState<{
    draft: ExtractionDraft
    decision: 'approve' | 'reject'
  } | null>(null)
  const [reviewerNote, setReviewerNote] = useState('')

  const handleCreateExtraction = (event: FormEvent) => {
    event.preventDefault()
    const nextErrors: Record<string, string> = {}

    if (!contractCode.trim()) nextErrors.contractCode = 'Contract code is required.'
    if (!documentId.trim()) nextErrors.documentId = 'Source document ID is required.'
    if (!clauseCode.trim()) nextErrors.clauseCode = 'Clause or addendum code is required.'
    if (!effectiveFrom) nextErrors.effectiveFrom = 'Effective start date is required.'
    if (nodeKind === 'addendum' && !targetClauseCode.trim()) {
      nextErrors.targetClauseCode = 'Addenda must specify a target clause code.'
    }
    if (effectiveTo && effectiveFrom && effectiveTo < effectiveFrom) {
      nextErrors.effectiveTo = 'End date cannot precede effective start date.'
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
        contract_code: contractCode.trim(),
        document_id: documentId.trim(),
        rule_version_id: ruleVersionId.trim() || null,
        node_kind: nodeKind,
        clause_code: clauseCode.trim(),
        target_clause_code: nodeKind === 'addendum' ? targetClauseCode.trim() : null,
        effective_from: effectiveFrom,
        effective_to: effectiveTo || null,
        payload: parsedPayload,
      },
      {
        onSuccess: (created) => {
          pushToast({
            tone: 'success',
            title: 'Extraction draft created',
            message: `${created.clause_code} entered pending review.`,
          })
          setClauseCode('')
          setTargetClauseCode('')
          setDocumentId('')
          setEffectiveFrom('')
          setEffectiveTo('')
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
        decision: {
          decision,
          reviewer_note: reviewerNote.trim() || undefined,
        },
      },
      {
        onSuccess: (res) => {
          pushToast({
            tone: 'success',
            title: res.status === 'approved' ? 'Draft approved' : 'Draft rejected',
            message: `${draft.clause_code} is now in terminal state "${res.status}".`,
          })
          setDraftDecisionTarget(null)
          setReviewerNote('')
        },
        onError: (err) => {
          pushToast({
            tone: 'error',
            title: 'Approval request failed',
            message: err instanceof Error ? err.message : 'Request failed.',
          })
        },
      },
    )
  }

  const confirmActivation = () => {
    if (!versionToActivate) return
    activateRuleVersion.mutate(versionToActivate.id, {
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
          title: 'Activation blocked by backend',
          message: err instanceof Error ? err.message : 'Request failed.',
        })
      },
    })
  }

  const isEligibleForActivation = (version: RuleVersion): boolean => {
    return (
      version.status !== 'active' &&
      version.status !== 'superseded' &&
      version.pending_count === 0 &&
      version.rejected_count === 0 &&
      version.approved_count > 0
    )
  }

  const draftColumns: TableColumn<ExtractionDraft>[] = [
    {
      key: 'code',
      header: 'Clause / Addendum',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <div className="row" style={{ gap: 6 }}>
            <Badge tone={row.node_kind === 'addendum' ? 'info' : 'neutral'}>{row.node_kind}</Badge>
            <strong className="mono">{row.clause_code}</strong>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              v{row.version_number}
            </span>
          </div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
            {row.contract_code}
            {row.target_clause_code ? ` → overrides ${row.target_clause_code}` : ''}
          </span>
        </div>
      ),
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
      key: 'source',
      header: 'Source',
      render: (row) => (
        <div className="stack-sm" style={{ gap: 2 }}>
          <span>{row.source_reference ?? '—'}</span>
          {row.model_provider && (
            <span className="mono" style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
              {row.model_provider}
              {row.model_version ? ` / ${row.model_version}` : ''}
            </span>
          )}
        </div>
      ),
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
              onClick={() => {
                setReviewerNote('')
                setDraftDecisionTarget({ draft: row, decision: 'approve' })
              }}
            >
              Approve
            </Button>
            <Button
              size="sm"
              variant="danger"
              onClick={() => {
                setReviewerNote('')
                setDraftDecisionTarget({ draft: row, decision: 'reject' })
              }}
            >
              Reject
            </Button>
          </div>
        )
      },
    },
  ]

  const versionColumns: TableColumn<RuleVersion>[] = [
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
      key: 'effective',
      header: 'Effective Window',
      render: (row) => (
        <span className="tabular">
          {formatDate(row.effective_from)} → {formatDate(row.effective_to)}
        </span>
      ),
    },
    {
      key: 'counts',
      header: 'Draft Approvals',
      render: (row) => (
        <span className="tabular" style={{ fontSize: '0.8125rem' }}>
          <strong>{row.approved_count}</strong> approved ·{' '}
          <strong>{row.pending_count}</strong> pending ·{' '}
          <strong>{row.rejected_count}</strong> rejected
        </span>
      ),
    },
    {
      key: 'status',
      header: 'Status',
      render: (row) => <StatusBadge status={row.status} />,
    },
    {
      key: 'actions',
      header: 'Activation',
      align: 'right',
      render: (row) => {
        if (row.status === 'active') {
          return (
            <span style={{ fontSize: '0.75rem', color: 'var(--status-success-text)' }}>
              Active {row.activated_at ? `(${formatDate(row.activated_at)})` : ''}
            </span>
          )
        }
        if (row.status === 'superseded') {
          return (
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Superseded</span>
          )
        }
        const eligible = isEligibleForActivation(row)
        return (
          <Button
            size="sm"
            variant={eligible ? 'primary' : 'secondary'}
            disabled={!eligible}
            title={
              eligible
                ? 'All contained extraction drafts are approved.'
                : 'Activation is blocked until every contained draft is approved and none are rejected.'
            }
            onClick={() => setVersionToActivate(row)}
          >
            {eligible ? 'Activate Version' : 'Blocked by Gate'}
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
            Human-in-the-loop approval gate for LLM-extracted clauses and addenda. Draft transitions
            are terminal (pending → approved or rejected).
          </p>
        </div>
        <Link to="/demo" className="btn btn-secondary">
          Load Demo Rules
        </Link>
      </header>

      <div className="banner banner-warning" role="note">
        <span>
          <strong>Approval Gate Invariant (ADR-003):</strong> A <code>RuleVersion</code> can only
          be activated once <strong>every</strong> contained extraction draft is approved (zero
          pending, zero rejected). Activation is always an explicit confirmed operation.
        </span>
      </div>

      <Card
        title="Rule Versions"
        description="POST /v1/rule-versions/{version_id}/activate — explicitly gated with confirmation modal."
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
            description="Create an extraction draft below or load the synthetic demo scenario to inspect approval gating."
          />
        ) : (
          <Table
            caption="Rule versions"
            columns={versionColumns}
            rows={ruleVersions}
            getRowKey={(row) => row.id}
          />
        )}
      </Card>

      <Card
        title="Extraction Drafts"
        description="POST /v1/rules/approvals/{extraction_id} — review provisional LLM outputs before promotion."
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
        description="POST /v1/rules/extractions — creates a pending ExtractionDraft (never auto-approved)."
      >
        <form className="stack" onSubmit={handleCreateExtraction} noValidate>
          {createExtraction.isError && (
            <ErrorState error={createExtraction.error} title="Draft creation failed" />
          )}
          <div className="grid-3">
            <Input
              label="Contract Code"
              placeholder="e.g. QS-2026-DEMO-01"
              value={contractCode}
              onChange={(e) => setContractCode(e.target.value)}
              error={formErrors.contractCode}
              required
            />
            <Input
              label="Document ID"
              placeholder="e.g. doc-addendum-02"
              value={documentId}
              onChange={(e) => setDocumentId(e.target.value)}
              error={formErrors.documentId}
              required
            />
            <Input
              label="Rule Version ID (Optional)"
              placeholder="e.g. rv-2026-v2"
              value={ruleVersionId}
              onChange={(e) => setRuleVersionId(e.target.value)}
            />
          </div>
          <div className="grid-3">
            <Select
              label="Node Kind"
              value={nodeKind}
              onChange={(e) =>
                setNodeKind(e.target.value as 'clause' | 'addendum' | 'statement')
              }
            >
              <option value="clause">Clause</option>
              <option value="addendum">Addendum</option>
              <option value="statement">Statement</option>
            </Select>
            <Input
              label="Clause / Addendum Code"
              placeholder="e.g. ADD-2026-04"
              value={clauseCode}
              onChange={(e) => setClauseCode(e.target.value)}
              error={formErrors.clauseCode}
              required
            />
            <Input
              label="Target Clause Code"
              placeholder="e.g. COMM-SLIDING-01"
              value={targetClauseCode}
              onChange={(e) => setTargetClauseCode(e.target.value)}
              error={formErrors.targetClauseCode}
              hint={nodeKind === 'addendum' ? 'Required for addenda.' : 'Optional for base clauses.'}
            />
          </div>
          <div className="grid-2">
            <Input
              label="Effective From"
              type="date"
              value={effectiveFrom}
              onChange={(e) => setEffectiveFrom(e.target.value)}
              error={formErrors.effectiveFrom}
              required
            />
            <Input
              label="Effective To (Optional)"
              type="date"
              value={effectiveTo}
              onChange={(e) => setEffectiveTo(e.target.value)}
              error={formErrors.effectiveTo}
            />
          </div>
          <Textarea
            label="Extracted Structured Payload (JSON)"
            value={payloadText}
            onChange={(e) => setPayloadText(e.target.value)}
            error={formErrors.payloadText}
            className="mono"
            required
          />
          <div className="row" style={{ justifyContent: 'flex-end' }}>
            <Button type="submit" variant="primary" loading={createExtraction.isPending}>
              Submit Pending Draft
            </Button>
          </div>
        </form>
      </Card>

      {/* Approve / Reject confirmation modal */}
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
              You are about to{' '}
              <strong>
                {draftDecisionTarget.decision === 'approve' ? 'approve' : 'reject'}
              </strong>{' '}
              <code className="mono">{draftDecisionTarget.draft.clause_code}</code> (
              {draftDecisionTarget.draft.node_kind} v{draftDecisionTarget.draft.version_number}) for
              contract <code className="mono">{draftDecisionTarget.draft.contract_code}</code>.
            </p>
            <Textarea
              label="Reviewer Note (Optional)"
              placeholder="Document verification rationale (avoid PII)."
              value={reviewerNote}
              onChange={(e) => setReviewerNote(e.target.value)}
            />
            {decideApproval.isError && (
              <ErrorState error={decideApproval.error} title="Decision failed" />
            )}
          </div>
        )}
      </Modal>

      {/* Rule Version Activation confirm modal */}
      <Modal
        open={Boolean(versionToActivate)}
        title="Confirm Rule Version Activation"
        description="Explicit activation promotes this rule version for deterministic reconciliation."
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
              Activate{' '}
              <strong className="mono">
                {versionToActivate.contract_code} v{versionToActivate.version_number}
              </strong>{' '}
              (effective {formatDate(versionToActivate.effective_from)})?
            </p>
            <div className="banner banner-info">
              <span>
                All <strong>{versionToActivate.approved_count}</strong> contained extraction drafts
                are approved (0 pending, 0 rejected). Any previously active version for this
                contract will be preserved as superseded rather than overwritten.
              </span>
            </div>
            {activateRuleVersion.isError && (
              <ErrorState error={activateRuleVersion.error} title="Activation failed" />
            )}
          </div>
        )}
      </Modal>
    </div>
  )
}
