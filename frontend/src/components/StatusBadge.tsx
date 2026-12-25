import { Badge, type BadgeTone } from './Badge.tsx'

export type StatusValue =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'draft'
  | 'eligible'
  | 'active'
  | 'superseded'
  | 'passed'
  | 'failed'
  | 'needs_review'
  | 'incomplete'
  | 'unable_to_determine'
  | 'open'
  | 'query_drafted'
  | 'resolved'
  | 'dismissed'
  | 'ready_for_review'
  | 'sent'
  | 'overcharge'
  | 'under_accrual'
  | 'match'

const STATUS_META: Record<StatusValue, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Pending Review', tone: 'warning' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'danger' },
  draft: { label: 'Draft', tone: 'neutral' },
  eligible: { label: 'Eligible to Activate', tone: 'info' },
  active: { label: 'Active', tone: 'success' },
  superseded: { label: 'Superseded', tone: 'neutral' },
  passed: { label: 'Passed', tone: 'success' },
  failed: { label: 'Discrepancy Found', tone: 'danger' },
  needs_review: { label: 'Needs Review', tone: 'warning' },
  incomplete: { label: 'Incomplete', tone: 'warning' },
  unable_to_determine: { label: 'Unable to Determine', tone: 'neutral' },
  open: { label: 'Open', tone: 'danger' },
  query_drafted: { label: 'Query Drafted', tone: 'info' },
  resolved: { label: 'Resolved', tone: 'success' },
  dismissed: { label: 'Dismissed', tone: 'neutral' },
  ready_for_review: { label: 'Ready for Review', tone: 'info' },
  sent: { label: 'Sent', tone: 'success' },
  overcharge: { label: 'Overcharge', tone: 'danger' },
  under_accrual: { label: 'Under-accrual', tone: 'warning' },
  match: { label: 'Match', tone: 'success' },
}

export function StatusBadge({ status }: { status: StatusValue | string }) {
  const meta = STATUS_META[status as StatusValue] ?? {
    label: status.replaceAll('_', ' '),
    tone: 'neutral' as BadgeTone,
  }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}
