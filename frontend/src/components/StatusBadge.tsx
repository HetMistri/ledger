import { Badge, type BadgeTone } from './Badge.tsx'

export type StatusValue =
  | 'pending'
  | 'approved'
  | 'rejected'
  | 'draft'
  | 'inactive'
  | 'active'
  | 'passed'
  | 'failed'
  | 'needs_review'
  | 'incomplete'
  | 'unable_to_determine'
  | 'open'
  | 'resolved'
  | 'overcharge'
  | 'under_accrual'
  | 'match'
  | 'commission_overcharge'
  | 'commission_underaccrual'
  | 'premium_mismatch'
  | 'loss_mismatch'

const STATUS_META: Record<StatusValue, { label: string; tone: BadgeTone }> = {
  pending: { label: 'Pending Review', tone: 'warning' },
  approved: { label: 'Approved', tone: 'success' },
  rejected: { label: 'Rejected', tone: 'danger' },
  draft: { label: 'Draft', tone: 'neutral' },
  inactive: { label: 'Inactive', tone: 'warning' },
  active: { label: 'Active', tone: 'success' },
  passed: { label: 'Passed', tone: 'success' },
  failed: { label: 'Discrepancy Found', tone: 'danger' },
  needs_review: { label: 'Needs Review', tone: 'warning' },
  incomplete: { label: 'Incomplete', tone: 'warning' },
  unable_to_determine: { label: 'Unable to Determine', tone: 'neutral' },
  open: { label: 'Open', tone: 'danger' },
  resolved: { label: 'Resolved', tone: 'success' },
  overcharge: { label: 'Overcharge', tone: 'danger' },
  under_accrual: { label: 'Under-accrual', tone: 'warning' },
  match: { label: 'Match', tone: 'success' },
  commission_overcharge: { label: 'Commission Overcharge', tone: 'danger' },
  commission_underaccrual: { label: 'Commission Under-accrual', tone: 'warning' },
  premium_mismatch: { label: 'Premium Mismatch', tone: 'danger' },
  loss_mismatch: { label: 'Loss Mismatch', tone: 'danger' },
}

export function StatusBadge({ status }: { status: StatusValue | string }) {
  const meta = STATUS_META[status as StatusValue] ?? {
    label: status.replaceAll('_', ' '),
    tone: 'neutral' as BadgeTone,
  }
  return <Badge tone={meta.tone}>{meta.label}</Badge>
}
