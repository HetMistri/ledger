/**
 * Shared TypeScript types for TreatyLedger API contracts.
 *
 * All monetary amounts are integer paise (INR) per ADR-004.
 * Rates are represented in basis points (integer bps; 100 bps = 1.00%)
 * to avoid floating-point arithmetic in the frontend data path.
 *
 * Note: Request/response field names beyond the entity sketch in
 * docs/ARCHITECTURE.md are tracked in docs/OPEN_QUESTIONS.md.
 * No PII fields are defined or collected here.
 */

export type CurrencyCode = 'INR'

/** Integer minor units (1 INR = 100 paise). Never pass floating-point values. */
export type Paise = number

/** Integer basis points (1% = 100 bps, e.g., 32.5% = 3250 bps). */
export type BasisPoints = number

export type ExtractionDraftStatus = 'pending' | 'approved' | 'rejected'

export type RuleVersionStatus = 'draft' | 'eligible' | 'active' | 'superseded'

export type ReconciliationStatus =
  | 'passed'
  | 'failed'
  | 'needs_review'
  | 'incomplete'
  | 'unable_to_determine'

export type ExceptionStatus = 'open' | 'query_drafted' | 'resolved' | 'dismissed'

export type QueryDraftStatus = 'draft' | 'ready_for_review' | 'sent'

export type DifferenceKind = 'overcharge' | 'under_accrual' | 'match'

export type TreatySourceKind = 'file_upload' | 'edgar_reference' | 'inline_json'

export interface RawDocumentRecord {
  id: string
  checksum: string
  source: TreatySourceKind | string
  metadata: Record<string, string>
  created_at?: string
}

export interface CreateTreatyRequest {
  contract_code: string
  source: TreatySourceKind
  source_reference: string
  effective_from: string
  effective_to?: string | null
  metadata?: Record<string, string>
}

export interface TreatyResponse {
  id: string
  contract_code: string
  source: string
  source_reference: string
  checksum: string
  effective_from: string
  effective_to: string | null
  metadata?: Record<string, string>
  created_at?: string
}

export interface StatementLineItem {
  line_code: string
  label: string
  amount_paise: Paise
  rate_bps?: BasisPoints | null
}

export interface CreateStatementRequest {
  contract_code: string
  statement_reference: string
  cedant_reference: string
  period_start: string
  period_end: string
  currency: CurrencyCode
  premium_paise: Paise
  loss_paise: Paise
  stated_commission_paise: Paise
  stated_commission_bps?: BasisPoints | null
  line_items?: StatementLineItem[]
}

export interface StatementResponse {
  id: string
  contract_code: string
  statement_reference: string
  cedant_reference: string
  period_start: string
  period_end: string
  currency: CurrencyCode
  premium_paise: Paise
  loss_paise: Paise
  stated_commission_paise: Paise
  stated_commission_bps: BasisPoints | null
  line_items: StatementLineItem[]
  checksum?: string
  created_at?: string
}

export interface Citation {
  id: string
  document_id?: string
  rule_version_id?: string
  clause_code: string
  addendum_code?: string | null
  version_number: number
  effective_from: string
  effective_to?: string | null
  source_order?: number | null
  section_ref?: string | null
  excerpt: string
  precedence_reason?: string | null
}

export interface CreateExtractionRequest {
  contract_code: string
  document_id: string
  rule_version_id?: string | null
  clause_code: string
  target_clause_code?: string | null
  node_kind: 'clause' | 'addendum' | 'statement'
  effective_from: string
  effective_to?: string | null
  payload: Record<string, unknown>
}

export interface ExtractionDraft {
  id: string
  rule_version_id: string | null
  contract_code: string
  node_kind: 'clause' | 'addendum' | 'statement'
  clause_code: string
  target_clause_code?: string | null
  version_number: number
  effective_from: string
  effective_to: string | null
  status: ExtractionDraftStatus
  payload: Record<string, unknown>
  model_provider?: string | null
  model_version?: string | null
  source_reference?: string | null
  reviewer_note?: string | null
  decided_at?: string | null
  created_at?: string
}

export interface ApprovalDecisionRequest {
  decision: 'approve' | 'reject'
  reviewer_note?: string
}

export interface ApprovalDecisionResponse {
  extraction_id: string
  status: ExtractionDraftStatus
  rule_version_id: string | null
  rule_version_eligible?: boolean
  reviewer_note?: string | null
  decided_at?: string
}

export interface RuleVersion {
  id: string
  contract_code: string
  version_number: number
  effective_from: string
  effective_to: string | null
  status: RuleVersionStatus
  extraction_draft_ids: string[]
  approved_count: number
  pending_count: number
  rejected_count: number
  activated_at?: string | null
  created_at?: string
}

export interface ActivateRuleVersionResponse {
  id: string
  contract_code: string
  version_number: number
  status: RuleVersionStatus
  activated_at: string
}

export interface ReconciliationMetricComparison {
  field: 'premium' | 'loss' | 'commission'
  label: string
  computed_paise: Paise
  stated_paise: Paise
  /** stated_paise - computed_paise (positive = overcharge, negative = under-accrual) */
  difference_paise: Paise
  computed_bps?: BasisPoints | null
  stated_bps?: BasisPoints | null
  difference_bps?: BasisPoints | null
}

export interface ReconcileRequest {
  statement_id: string
  contract_code: string
  resolution_date: string
  rule_version_id?: string | null
}

export interface ReconciliationResult {
  id: string
  statement_id: string
  statement_reference: string
  contract_code: string
  resolution_date: string
  rule_version_id: string | null
  rule_version_number?: number | null
  currency: CurrencyCode
  status: ReconciliationStatus
  has_discrepancy: boolean
  comparisons: ReconciliationMetricComparison[]
  overcharge_paise: Paise
  discrepancy_summary?: string | null
  citations: Citation[]
  is_synthetic_demo?: boolean
  created_at?: string
}

export interface CreateExceptionRequest {
  reconciliation_id: string
  type: string
  description: string
  discrepancy_paise?: Paise
}

export interface ExceptionRecord {
  id: string
  reconciliation_id: string
  statement_reference?: string | null
  contract_code?: string | null
  type: string
  description: string
  discrepancy_paise?: Paise | null
  status: ExceptionStatus
  created_at?: string
}

export interface CreateQueryDraftRequest {
  exception_id: string
  cedant_reference: string
  wording?: string
}

export interface QueryDraft {
  id: string
  exception_id: string
  cedant_reference: string
  wording: string
  status: QueryDraftStatus
  citations?: Citation[]
  created_at?: string
}

export interface ApiErrorPayload {
  detail?: string | Array<{ msg?: string; loc?: Array<string | number> }>
  message?: string
  code?: string
}
