/**
 * Shared TypeScript types aligned with accepted ADR-006 (backend/app/api/schemas.py,
 * backend/app/exceptions/schemas.py) and Person A's StatementDocument schema
 * (backend/app/ingestion/schemas.py).
 *
 * Invariants:
 * - All monetary amounts are integer paise (INR) per ADR-004.
 * - Rates are integer basis points (1% = 100 bps, e.g., 32.5% = 3250 bps).
 * - Requests follow Pydantic strict + extra="forbid" semantics.
 * - No PII fields are defined or collected.
 */

export type CurrencyCode = 'INR'

/** Backend `max_length` on raw_document_id, statement_id, reconciliation_id, exception_id. */
export const MAX_ID_LENGTH = 36

/** Integer minor units (1 INR = 100 paise). Never pass floating-point values. */
export type Paise = number

/** Integer basis points (1% = 100 bps, e.g., 32.5% = 3250 bps). */
export type BasisPoints = number

export type LineType = 'premium' | 'loss' | 'commission'

export type ExtractionDraftStatus = 'pending' | 'approved' | 'rejected'

export type RuleVersionStatus = 'inactive' | 'active'

export type ExceptionType =
  | 'commission_overcharge'
  | 'commission_underaccrual'
  | 'premium_mismatch'
  | 'loss_mismatch'
  | 'needs_review'

export type ExceptionStatus = 'open' | 'resolved'

export type QueryDraftStatus = 'draft'

export type DifferenceKind = 'overcharge' | 'under_accrual' | 'match'

/** ADR-006 fixed error envelope. */
export interface ApiErrorEnvelope {
  error?: {
    code?: string
    message?: string
    details?: string[]
  }
  detail?: string
  message?: string
}

/** POST /v1/treaties response (RawDocumentRead). */
export interface RawDocumentRead {
  id: string
  sha256: string
  source_kind: string
  content_type: string
  size_bytes: number
  metadata: Record<string, unknown>
  created_at?: string | null
}

/** POST /v1/treaties input (raw application/octet-stream + ?filename=). */
export interface UploadTreatyInput {
  filename: string
  content: Blob | ArrayBuffer | Uint8Array
  contentType?: string
}

/** StatementLine (Person A, extra="forbid", strict=True). */
export interface StatementLine {
  line_type: LineType
  amount_paise: Paise
  rate_bps: BasisPoints | null
  description: string | null
}

/** POST /v1/statements request (StatementDocument). */
export interface StatementDocument {
  statement_ref: string
  contract_code: string
  period_start: string
  period_end: string
  currency: CurrencyCode
  cedant_ref: string
  lines: StatementLine[]
}

/** POST /v1/statements response (StatementRead). */
export interface StatementRead {
  id: string
  raw_document_id: string
  statement_ref: string
  contract_code: string
  period_start: string
  period_end: string
  currency: CurrencyCode
  cedant_ref: string
  lines: StatementLine[]
  created_at?: string | null
}

/** Citation (backend/app/exceptions/schemas.py). */
export interface Citation {
  clause_code: string
  addendum_ref?: string | null
  source_document_id?: string | null
}

/** POST /v1/rules/extractions request (ExtractionCreateRequest). */
export interface ExtractionCreateRequest {
  raw_document_id: string
  payload: Record<string, unknown>
}

/** POST /v1/rules/approvals/{extraction_id} request (ExtractionDecisionRequest). */
export interface ExtractionDecisionRequest {
  decision: 'approve' | 'reject'
}

/** ExtractionDraftRead (response for create extraction & approval decision). */
export interface ExtractionDraftRead {
  id: string
  raw_document_id: string
  status: ExtractionDraftStatus
  payload: Record<string, unknown>
  /** Inactive rule version created by approving a clause or addendum draft. */
  rule_version_id?: string | null
  created_at?: string | null
}

/** POST /v1/rule-versions/{version_id}/activate response (RuleVersionRead). */
export interface RuleVersionRead {
  id: string
  contract_code: string
  version_number: number
  status: RuleVersionStatus
  activated_at?: string | null
}

/** POST /v1/reconcile request (ReconcileRequest). */
export interface ReconcileRequest {
  statement_id: string
  resolution_date: string
}

/** ReconciliationResultRead (POST /v1/reconcile & GET /v1/reconcile/{id}). */
export interface ReconciliationResultRead {
  id: string
  statement_id: string
  status: string
  computed_amounts: Record<string, Paise>
  stated_amounts: Record<string, Paise>
  discrepancies: Array<Record<string, unknown>>
  citations: Citation[]
  warnings?: string[]
  created_at?: string | null
  /** Frontend-only marker for locally loaded synthetic demo fixtures. */
  is_synthetic_demo?: boolean
}

/** POST /v1/exceptions request (ExceptionCreateRequest). */
export interface ExceptionCreateRequest {
  reconciliation_id: string
  statement_id: string
  exception_type: ExceptionType
  stated_amount_paise: Paise
  computed_amount_paise: Paise
  difference_paise: Paise
  citation: Citation
}

/** POST /v1/query-drafts request (QueryDraftCreateRequest). */
export interface QueryDraftCreateRequest {
  exception_id: string
}

/** QueryDraftRead (returned directly or nested on ExceptionRead). */
export interface QueryDraftRead {
  id: string
  exception_id: string
  cedant_ref: string
  statement_ref: string
  contract_code: string
  wording: string
  status: QueryDraftStatus
  created_at?: string | null
}

/** POST /v1/exceptions response (ExceptionRead). */
export interface ExceptionRead {
  id: string
  reconciliation_id: string
  statement_id: string
  exception_type: ExceptionType
  stated_amount_paise: Paise
  computed_amount_paise: Paise
  difference_paise: Paise
  citation: Citation
  status: ExceptionStatus
  query_draft: QueryDraftRead
  created_at?: string | null
}
