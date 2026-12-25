/**
 * Synthetic demo fixture aligned exactly with Person A's
 * backend/tests/fixtures/statements/demo_overcharge.json and Person D's
 * ADR-006 schemas (no PII):
 *
 * - Statement ref: DEMO-2026-Q1 / Contract: TL-DEMO-TREATY / Cedant: CEDANT-DEMO-001
 * - Premium: 10,000,000.00 INR = 1,000,000,000 paise
 * - Loss:     1,500,000.00 INR =   150,000,000 paise
 * - Stated commission:   32.50% (3250 bps) = 325,000,000 paise
 * - Computed commission: 30.00% (3000 bps) = 300,000,000 paise
 * - Overcharge:           2.50% ( 250 bps) =  25,000,000 paise (250,000.00 INR)
 */

import type {
  ExceptionRead,
  ExtractionDraftRead,
  QueryDraftRead,
  RawDocumentRead,
  ReconciliationResultRead,
  RuleVersionRead,
  StatementDocument,
  StatementRead,
} from '../types/api.ts'

export const DEMO_CONTRACT_CODE = 'TL-DEMO-TREATY'
export const DEMO_CEDANT_REF = 'CEDANT-DEMO-001'
export const DEMO_RAW_DOCUMENT_ID = 'raw-demo-treaty-001'
export const DEMO_STATEMENT_ID = 'stmt-demo-2026-q1'
export const DEMO_RECONCILIATION_ID = 'recon-demo-2026-q1'
export const DEMO_RULE_VERSION_ID = 'rv-demo-v2'
export const DEMO_EXCEPTION_ID = 'exc-demo-comm-001'

export const DEMO_RAW_DOCUMENT: RawDocumentRead = {
  id: DEMO_RAW_DOCUMENT_ID,
  sha256: 'demo000000000000000000000000000000000000000000000000000000000001',
  source_kind: 'treaty_file',
  content_type: 'application/pdf',
  size_bytes: 18432,
  metadata: { filename: 'tl-demo-treaty-addendum-2.pdf', synthetic: true },
  created_at: '2026-01-10T09:00:00Z',
}

/** Matches backend/tests/fixtures/statements/demo_overcharge.json. */
export const DEMO_STATEMENT_DOCUMENT: StatementDocument = {
  statement_ref: 'DEMO-2026-Q1',
  contract_code: DEMO_CONTRACT_CODE,
  period_start: '2026-01-01',
  period_end: '2026-03-31',
  currency: 'INR',
  cedant_ref: DEMO_CEDANT_REF,
  lines: [
    {
      line_type: 'premium',
      amount_paise: 1_000_000_000,
      rate_bps: null,
      description: 'Quarterly written premium (10,000,000 INR)',
    },
    {
      line_type: 'loss',
      amount_paise: 150_000_000,
      rate_bps: null,
      description: 'Quarterly incurred loss (1,500,000 INR)',
    },
    {
      line_type: 'commission',
      amount_paise: 325_000_000,
      rate_bps: 3250,
      description: 'Stated commission at 32.5% (3,250,000 INR)',
    },
  ],
}

export const DEMO_STATEMENT: StatementRead = {
  id: DEMO_STATEMENT_ID,
  raw_document_id: DEMO_RAW_DOCUMENT_ID,
  ...DEMO_STATEMENT_DOCUMENT,
  created_at: '2026-04-05T09:30:00Z',
}

export const DEMO_EXTRACTION_DRAFTS: ExtractionDraftRead[] = [
  {
    id: 'ext-demo-clause-comm-v1',
    raw_document_id: DEMO_RAW_DOCUMENT_ID,
    status: 'approved',
    payload: {
      contract_code: DEMO_CONTRACT_CODE,
      node_kind: 'clause',
      clause_code: 'COMM-SLIDING-01',
      version_number: 1,
      effective_from: '2025-01-01',
      base_commission_bps: 3250,
    },
    created_at: '2026-01-10T10:15:00Z',
  },
  {
    id: 'ext-demo-addendum-02',
    raw_document_id: DEMO_RAW_DOCUMENT_ID,
    status: 'approved',
    payload: {
      contract_code: DEMO_CONTRACT_CODE,
      node_kind: 'addendum',
      clause_code: 'ADD-2026-02',
      target_clause_code: 'COMM-SLIDING-01',
      version_number: 2,
      effective_from: '2026-01-01',
      override_commission_bps: 3000,
    },
    created_at: '2026-01-15T13:05:00Z',
  },
  {
    id: 'ext-demo-addendum-03-pending',
    raw_document_id: DEMO_RAW_DOCUMENT_ID,
    status: 'pending',
    payload: {
      contract_code: DEMO_CONTRACT_CODE,
      node_kind: 'addendum',
      clause_code: 'ADD-2026-03',
      target_clause_code: 'COMM-SLIDING-01',
      version_number: 3,
      effective_from: '2026-07-01',
      override_commission_bps: 2950,
    },
    created_at: '2026-04-12T08:40:00Z',
  },
]

export const DEMO_RULE_VERSIONS: RuleVersionRead[] = [
  {
    id: DEMO_RULE_VERSION_ID,
    contract_code: DEMO_CONTRACT_CODE,
    version_number: 2,
    status: 'active',
    activated_at: '2026-01-16T09:00:00Z',
  },
  {
    id: 'rv-demo-v3-inactive',
    contract_code: DEMO_CONTRACT_CODE,
    version_number: 3,
    status: 'inactive',
    activated_at: null,
  },
]

export const DEMO_RECONCILIATION_RESULT: ReconciliationResultRead = {
  id: DEMO_RECONCILIATION_ID,
  statement_id: DEMO_STATEMENT_ID,
  status: 'failed',
  computed_amounts: {
    premium: 1_000_000_000,
    loss: 150_000_000,
    commission: 300_000_000,
  },
  stated_amounts: {
    premium: 1_000_000_000,
    loss: 150_000_000,
    commission: 325_000_000,
  },
  discrepancies: [
    {
      field: 'commission',
      exception_type: 'commission_overcharge',
      stated_amount_paise: 325_000_000,
      computed_amount_paise: 300_000_000,
      difference_paise: 25_000_000,
      stated_bps: 3250,
      computed_bps: 3000,
      difference_bps: 250,
      summary:
        'Stated commission of 32.50% (325,000,000 paise) exceeds required 30.00% (300,000,000 paise) under Addendum ADD-2026-02 — overcharge of 25,000,000 paise (250,000.00 INR).',
    },
  ],
  citations: [
    {
      clause_code: 'COMM-SLIDING-01',
      addendum_ref: 'ADD-2026-02',
      source_document_id: DEMO_RAW_DOCUMENT_ID,
    },
    {
      clause_code: 'COMM-SLIDING-01',
      addendum_ref: null,
      source_document_id: DEMO_RAW_DOCUMENT_ID,
    },
  ],
  created_at: '2026-04-05T09:32:00Z',
  is_synthetic_demo: true,
}

export const DEMO_QUERY_DRAFT: QueryDraftRead = {
  id: 'qd-demo-2026-q1',
  exception_id: DEMO_EXCEPTION_ID,
  cedant_ref: DEMO_CEDANT_REF,
  statement_ref: DEMO_STATEMENT.statement_ref,
  contract_code: DEMO_CONTRACT_CODE,
  status: 'draft',
  wording: [
    `Subject: TreatyLedger Discrepancy Query - ${DEMO_STATEMENT.statement_ref} (${DEMO_CONTRACT_CODE})`,
    '',
    `Cedant reference: ${DEMO_CEDANT_REF}`,
    `Contract code: ${DEMO_CONTRACT_CODE}`,
    `Statement reference: ${DEMO_STATEMENT.statement_ref}`,
    'Exception type: commission_overcharge',
    'Stated amount: 3250000 INR 00 paise (325000000 paise)',
    'Computed amount: 3000000 INR 00 paise (300000000 paise)',
    'Difference (stated - computed): 250000 INR 00 paise (25000000 paise)',
    `Citation: clause COMM-SLIDING-01, addendum ADD-2026-02, source document ${DEMO_RAW_DOCUMENT_ID}`,
    '',
    'Please review the discrepancy above and provide confirmation or supporting treaty documentation.',
    '',
    '[DRAFT TEMPLATE — NOT REVIEWED FOR LEGAL SUFFICIENCY]',
  ].join('\n'),
  created_at: '2026-04-05T09:36:00Z',
}

export const DEMO_EXCEPTION: ExceptionRead = {
  id: DEMO_EXCEPTION_ID,
  reconciliation_id: DEMO_RECONCILIATION_ID,
  statement_id: DEMO_STATEMENT_ID,
  exception_type: 'commission_overcharge',
  stated_amount_paise: 325_000_000,
  computed_amount_paise: 300_000_000,
  difference_paise: 25_000_000,
  citation: {
    clause_code: 'COMM-SLIDING-01',
    addendum_ref: 'ADD-2026-02',
    source_document_id: DEMO_RAW_DOCUMENT_ID,
  },
  status: 'open',
  query_draft: DEMO_QUERY_DRAFT,
  created_at: '2026-04-05T09:35:00Z',
}
