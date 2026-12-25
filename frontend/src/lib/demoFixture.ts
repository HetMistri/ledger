/**
 * Synthetic demo fixture matching the documented demo case in README.md,
 * docs/ARCHITECTURE.md, and docs/FRONTEND.md:
 *
 * - Premium: 10,000,000.00 INR = 1,000,000,000 paise (integer)
 * - Stated commission: 32.5% (3250 bps) = 3,250,000.00 INR = 325,000,000 paise
 * - Computed (required) commission: 30.0% (3000 bps) = 3,000,000.00 INR = 300,000,000 paise
 * - Overcharge: 2.5% (250 bps) = 250,000.00 INR = 25,000,000 paise
 *
 * Contains NO PII (synthetic contract and cedant codes only).
 * Clearly flagged as synthetic demo data (is_synthetic_demo: true).
 */

import type {
  ExceptionRecord,
  ExtractionDraft,
  QueryDraft,
  ReconciliationResult,
  RuleVersion,
  StatementResponse,
} from '../types/api.ts'

export const DEMO_CONTRACT_CODE = 'QS-2026-DEMO-01'
export const DEMO_CEDANT_REFERENCE = 'CED-SYNTH-001'
export const DEMO_STATEMENT_ID = 'stmt-demo-2026-q1'
export const DEMO_RECONCILIATION_ID = 'recon-demo-2026-q1'
export const DEMO_RULE_VERSION_ID = 'rv-demo-v2'
export const DEMO_EXCEPTION_ID = 'exc-demo-comm-001'

export const DEMO_STATEMENT: StatementResponse = {
  id: DEMO_STATEMENT_ID,
  contract_code: DEMO_CONTRACT_CODE,
  statement_reference: 'STMT-2026-Q1-DEMO',
  cedant_reference: DEMO_CEDANT_REFERENCE,
  period_start: '2026-01-01',
  period_end: '2026-03-31',
  currency: 'INR',
  // 10,000,000.00 INR in integer paise
  premium_paise: 1_000_000_000,
  // 6,200,000.00 INR in integer paise (62% illustrative loss ratio)
  loss_paise: 620_000_000,
  // 3,250,000.00 INR in integer paise (32.50% stated)
  stated_commission_paise: 325_000_000,
  stated_commission_bps: 3250,
  line_items: [
    {
      line_code: 'GWP',
      label: 'Gross Written Premium (Ceded)',
      amount_paise: 1_000_000_000,
      rate_bps: 10000,
    },
    {
      line_code: 'INCURRED_LOSS',
      label: 'Incurred Claims & Loss Reserve Movement',
      amount_paise: 620_000_000,
      rate_bps: 6200,
    },
    {
      line_code: 'CEDING_COMM',
      label: 'Ceding Commission Deducted (Stated)',
      amount_paise: 325_000_000,
      rate_bps: 3250,
    },
  ],
  checksum: 'sha256:demo-synthetic-q1-2026-statement',
  created_at: '2026-04-05T09:30:00Z',
}

export const DEMO_EXTRACTION_DRAFTS: ExtractionDraft[] = [
  {
    id: 'ext-demo-clause-comm-v1',
    rule_version_id: 'rv-demo-v1',
    contract_code: DEMO_CONTRACT_CODE,
    node_kind: 'clause',
    clause_code: 'COMM-SLIDING-01',
    target_clause_code: null,
    version_number: 1,
    effective_from: '2025-01-01',
    effective_to: null,
    status: 'approved',
    payload: {
      base_commission_bps: 3250,
      summary: 'Original quota-share ceding commission baseline (32.50%).',
    },
    model_provider: 'synthetic-demo',
    model_version: 'fixture-v1',
    source_reference: 'Base Treaty Schedule, Article 7.1',
    reviewer_note: 'Verified against base treaty schedule.',
    decided_at: '2026-01-10T11:00:00Z',
    created_at: '2026-01-10T10:15:00Z',
  },
  {
    id: 'ext-demo-addendum-02',
    rule_version_id: DEMO_RULE_VERSION_ID,
    contract_code: DEMO_CONTRACT_CODE,
    node_kind: 'addendum',
    clause_code: 'ADD-2026-02',
    target_clause_code: 'COMM-SLIDING-01',
    version_number: 2,
    effective_from: '2026-01-01',
    effective_to: null,
    status: 'approved',
    payload: {
      override_commission_bps: 3000,
      loss_ratio_band: '60.00% - 65.00%',
      summary: 'Overrides COMM-SLIDING-01 commission cap to 30.00% for Q1 2026 onward.',
    },
    model_provider: 'synthetic-demo',
    model_version: 'fixture-v1',
    source_reference: 'Addendum No. 2, Section 3.2',
    reviewer_note: 'Supersedes Article 7.1 commission rate effective 2026-01-01.',
    decided_at: '2026-01-15T14:20:00Z',
    created_at: '2026-01-15T13:05:00Z',
  },
  {
    id: 'ext-demo-addendum-03-pending',
    rule_version_id: 'rv-demo-v3-draft',
    contract_code: DEMO_CONTRACT_CODE,
    node_kind: 'addendum',
    clause_code: 'ADD-2026-03',
    target_clause_code: 'COMM-SLIDING-01',
    version_number: 3,
    effective_from: '2026-07-01',
    effective_to: null,
    status: 'pending',
    payload: {
      override_commission_bps: 2950,
      summary: 'Proposed H2 2026 sliding-scale commission adjustment (pending review).',
    },
    model_provider: 'synthetic-demo',
    model_version: 'fixture-v1',
    source_reference: 'Draft Addendum No. 3, Section 2.1',
    created_at: '2026-04-12T08:40:00Z',
  },
]

export const DEMO_RULE_VERSIONS: RuleVersion[] = [
  {
    id: DEMO_RULE_VERSION_ID,
    contract_code: DEMO_CONTRACT_CODE,
    version_number: 2,
    effective_from: '2026-01-01',
    effective_to: null,
    status: 'active',
    extraction_draft_ids: ['ext-demo-clause-comm-v1', 'ext-demo-addendum-02'],
    approved_count: 2,
    pending_count: 0,
    rejected_count: 0,
    activated_at: '2026-01-16T09:00:00Z',
    created_at: '2026-01-15T14:25:00Z',
  },
  {
    id: 'rv-demo-v3-draft',
    contract_code: DEMO_CONTRACT_CODE,
    version_number: 3,
    effective_from: '2026-07-01',
    effective_to: null,
    status: 'draft',
    extraction_draft_ids: ['ext-demo-addendum-03-pending'],
    approved_count: 0,
    pending_count: 1,
    rejected_count: 0,
    created_at: '2026-04-12T08:45:00Z',
  },
]

export const DEMO_RECONCILIATION_RESULT: ReconciliationResult = {
  id: DEMO_RECONCILIATION_ID,
  statement_id: DEMO_STATEMENT_ID,
  statement_reference: DEMO_STATEMENT.statement_reference,
  contract_code: DEMO_CONTRACT_CODE,
  resolution_date: '2026-03-31',
  rule_version_id: DEMO_RULE_VERSION_ID,
  rule_version_number: 2,
  currency: 'INR',
  status: 'failed',
  has_discrepancy: true,
  // 325,000,000 - 300,000,000 = 25,000,000 paise (250,000.00 INR overcharge)
  overcharge_paise: 25_000_000,
  discrepancy_summary:
    'Stated ceding commission of 32.50% exceeds the contractually required 30.00% rate under Addendum No. 2 (ADD-2026-02), resulting in an overcharge of 2.50% of premium (250,000.00 INR / 25,000,000 paise).',
  comparisons: [
    {
      field: 'premium',
      label: 'Ceded Premium',
      computed_paise: 1_000_000_000,
      stated_paise: 1_000_000_000,
      difference_paise: 0,
      computed_bps: null,
      stated_bps: null,
      difference_bps: null,
    },
    {
      field: 'loss',
      label: 'Incurred Loss',
      computed_paise: 620_000_000,
      stated_paise: 620_000_000,
      difference_paise: 0,
      computed_bps: 6200,
      stated_bps: 6200,
      difference_bps: 0,
    },
    {
      field: 'commission',
      label: 'Ceding Commission',
      computed_paise: 300_000_000,
      stated_paise: 325_000_000,
      difference_paise: 25_000_000,
      computed_bps: 3000,
      stated_bps: 3250,
      difference_bps: 250,
    },
  ],
  citations: [
    {
      id: 'cit-demo-add-02',
      document_id: 'doc-demo-addendum-02',
      rule_version_id: DEMO_RULE_VERSION_ID,
      clause_code: 'COMM-SLIDING-01',
      addendum_code: 'ADD-2026-02',
      version_number: 2,
      effective_from: '2026-01-01',
      effective_to: null,
      source_order: 2,
      section_ref: 'Addendum No. 2, Section 3.2',
      excerpt:
        'Effective 2026-01-01, overriding Article 7.1 (COMM-SLIDING-01 v1): where the quarterly incurred loss ratio falls within 60.00% to 65.00%, the ceding commission rate shall be 30.00% of gross written premium ceded.',
      precedence_reason:
        'Selected by greatest effective_from (2026-01-01 > 2025-01-01), version_number (2 > 1), and source_order (2).',
    },
    {
      id: 'cit-demo-base-01',
      document_id: 'doc-demo-treaty-base',
      rule_version_id: 'rv-demo-v1',
      clause_code: 'COMM-SLIDING-01',
      addendum_code: null,
      version_number: 1,
      effective_from: '2025-01-01',
      effective_to: null,
      source_order: 1,
      section_ref: 'Base Treaty Schedule, Article 7.1',
      excerpt:
        'Baseline ceding commission shall be 32.50% of gross written premium ceded, subject to subsequent addenda issued for the contract code.',
      precedence_reason: 'Superseded by Addendum No. 2 (ADD-2026-02) for resolution date 2026-03-31.',
    },
  ],
  is_synthetic_demo: true,
  created_at: '2026-04-05T09:32:00Z',
}

export const DEMO_EXCEPTION: ExceptionRecord = {
  id: DEMO_EXCEPTION_ID,
  reconciliation_id: DEMO_RECONCILIATION_ID,
  statement_reference: DEMO_STATEMENT.statement_reference,
  contract_code: DEMO_CONTRACT_CODE,
  type: 'COMMISSION_OVERCHARGE',
  description:
    'Quarterly statement STMT-2026-Q1-DEMO applies a 32.50% ceding commission (325,000,000 paise) instead of the 30.00% rate (300,000,000 paise) mandated by Addendum No. 2 (ADD-2026-02). Discrepancy: 25,000,000 paise overcharge.',
  discrepancy_paise: 25_000_000,
  status: 'query_drafted',
  created_at: '2026-04-05T09:35:00Z',
}

export const DEMO_QUERY_DRAFT: QueryDraft = {
  id: 'qd-demo-2026-q1',
  exception_id: DEMO_EXCEPTION_ID,
  cedant_reference: DEMO_CEDANT_REFERENCE,
  status: 'ready_for_review',
  wording: [
    `Subject: Commission Rate Discrepancy Query — Contract ${DEMO_CONTRACT_CODE} / Statement STMT-2026-Q1-DEMO`,
    '',
    `To: Cedant Account Reference ${DEMO_CEDANT_REFERENCE}`,
    '',
    'During verification of quarterly bordereau STMT-2026-Q1-DEMO (period 2026-01-01 to 2026-03-31), TreatyLedger identified a commission discrepancy against the active treaty terms:',
    '',
    '- Ceded Premium: INR 1,00,00,000.00 (1,000,000,000 paise)',
    '- Incurred Loss (62.00% loss ratio): INR 62,00,000.00 (620,000,000 paise)',
    '- Stated Ceding Commission (32.50%): INR 32,50,000.00 (325,000,000 paise)',
    '- Contractually Required Commission (30.00%): INR 30,00,000.00 (300,000,000 paise)',
    '- Overcharge Variance (+2.50%): INR 2,50,000.00 (25,000,000 paise)',
    '',
    'Citation: Addendum No. 2 (ADD-2026-02, Section 3.2), effective 2026-01-01, overrides Base Treaty Schedule Article 7.1 (COMM-SLIDING-01 v1) and sets ceding commission to 30.00% within the 60.00%-65.00% loss ratio band.',
    '',
    'Please confirm whether an updated statement reflecting the 30.00% ceding commission will be issued, or provide the executed addendum superseding ADD-2026-02 for the Q1 2026 accounting period.',
    '',
    '[SYNTHETIC DEMO DRAFT — Pending legal wording approval per OPEN_QUESTIONS.md]',
  ].join('\n'),
  citations: DEMO_RECONCILIATION_RESULT.citations,
  created_at: '2026-04-05T09:36:00Z',
}
