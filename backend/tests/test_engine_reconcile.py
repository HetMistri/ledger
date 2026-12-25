"""Reconciliation engine tests including the documented demo case (C4 + C5).

Demo case (docs/TODOS.md C5, docs/ARCHITECTURE.md, README.md):
- Premium: 10,000,000.00 INR = 1,000,000,000 integer paise
- Stated commission: 32.50% (3250 bps) = 3,250,000.00 INR = 325,000,000 paise
- Required commission (overriding addendum): 30.00% (3000 bps) = 300,000,000 paise
- Expected overcharge: 2.50% (250 bps) = 250,000.00 INR = 25,000,000 paise
- Exact overriding addendum citation + superseded base clause citation attached.
"""

from __future__ import annotations

import json
import unittest
from datetime import date, datetime
from pathlib import Path

from app.engine.models import (
    AddendumRecord,
    ClauseRecord,
    DifferenceKind,
    ReconciliationStatus,
    StatementInput,
)
from app.engine.reconcile import reconcile_statement


class TestReconciliationEngine(unittest.TestCase):
    def setUp(self) -> None:
        self.base_clause = ClauseRecord(
            id="clause-comm-v1",
            contract_code="QS-2026-DEMO-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 3250},
            rule_version_id="rv-demo-v1",
            source_reference="Base Treaty Schedule, Article 7.1",
            excerpt="Baseline ceding commission shall be 32.50% of gross written premium ceded.",
        )
        self.addendum_02 = AddendumRecord(
            id="add-2026-02",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-2026-02",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"override_commission_bps": 3000},
            rule_version_id="rv-demo-v2",
            source_reference="Addendum No. 2, Section 3.2",
            excerpt=(
                "Effective 2026-01-01, overriding Article 7.1: ceding commission rate "
                "shall be 30.00% of gross written premium ceded."
            ),
        )

    def test_demo_case_32_5_vs_30_overcharge_250k_with_citation(self) -> None:
        """C5: 32.5% stated vs 30% required -> 250,000 overcharge (25,000,000 paise)."""
        statement = StatementInput(
            statement_reference="STMT-2026-Q1-DEMO",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            currency="INR",
            premium_paise=1_000_000_000,  # 10,000,000.00 INR
            loss_paise=620_000_000,       # 6,200,000.00 INR (62.00% loss ratio)
            stated_commission_paise=325_000_000,  # 32.50%
            stated_commission_bps=3250,
        )

        result = reconcile_statement(
            statement,
            clauses=[self.base_clause],
            addenda=[self.addendum_02],
        )

        self.assertEqual(result.status, ReconciliationStatus.FAILED)
        self.assertTrue(result.has_discrepancy)
        # Exact integer paise overcharge = 250,000.00 major units = 25,000,000 paise
        self.assertEqual(result.overcharge_paise, 25_000_000)
        self.assertEqual(len(result.discrepancies), 1)

        disc = result.discrepancies[0]
        self.assertEqual(disc.field, "commission")
        self.assertEqual(disc.kind, DifferenceKind.OVERCHARGE)
        self.assertEqual(disc.amount_paise, 25_000_000)
        self.assertEqual(disc.rate_diff_bps, 250)  # +2.50%

        # Citations cite exact overriding addendum first, then superseded base clause
        self.assertEqual(len(result.citations), 2)
        self.assertEqual(result.citations[0].addendum_code, "ADD-2026-02")
        self.assertEqual(result.citations[0].source_reference, "Addendum No. 2, Section 3.2")
        self.assertIsNone(result.citations[1].addendum_code)
        self.assertEqual(result.citations[1].clause_code, "COMM-SLIDING-01")

        # Reproducibility: calling again produces identical deterministic ID and output
        repeat = reconcile_statement(
            statement,
            clauses=[self.base_clause],
            addenda=[self.addendum_02],
        )
        self.assertEqual(result.reconciliation_id, repeat.reconciliation_id)
        self.assertEqual(result, repeat)

    def test_exact_match_passes(self) -> None:
        statement = StatementInput(
            statement_reference="STMT-2026-Q1-OK",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=300_000_000,
            stated_commission_bps=3000,
        )
        result = reconcile_statement(statement, [self.base_clause], [self.addendum_02])
        self.assertEqual(result.status, ReconciliationStatus.PASSED)
        self.assertFalse(result.has_discrepancy)
        self.assertEqual(result.overcharge_paise, 0)
        self.assertEqual(result.discrepancies, ())

    def test_under_accrual_is_flagged_negative(self) -> None:
        statement = StatementInput(
            statement_reference="STMT-2026-Q1-UNDER",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=280_000_000,  # 28.00%
            stated_commission_bps=2800,
        )
        result = reconcile_statement(statement, [self.base_clause], [self.addendum_02])
        self.assertEqual(result.status, ReconciliationStatus.FAILED)
        self.assertEqual(result.overcharge_paise, -20_000_000)
        self.assertEqual(result.discrepancies[0].kind, DifferenceKind.UNDER_ACCRUAL)
        self.assertEqual(result.discrepancies[0].rate_diff_bps, -200)

    def test_sliding_scale_tbd_returns_unable_to_determine(self) -> None:
        sliding_clause = ClauseRecord(
            id="clause-slide-v1",
            contract_code="QS-2026-DEMO-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={"commission_formula": "sliding_scale"},
        )
        statement = StatementInput(
            statement_reference="STMT-SLIDE",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=325_000_000,
        )
        result = reconcile_statement(statement, [sliding_clause])
        self.assertEqual(result.status, ReconciliationStatus.UNABLE_TO_DETERMINE)
        self.assertFalse(result.has_discrepancy)
        self.assertTrue(any("OPEN_QUESTIONS.md" in w for w in result.warnings))

    def test_currency_mismatch_returns_needs_review(self) -> None:
        statement = StatementInput(
            statement_reference="STMT-USD",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            currency="USD",
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=325_000_000,
        )
        result = reconcile_statement(statement, [self.base_clause], [self.addendum_02])
        self.assertEqual(result.status, ReconciliationStatus.NEEDS_REVIEW)

    def test_declared_bps_mismatch_emits_warning_and_needs_review(self) -> None:
        statement = StatementInput(
            statement_reference="STMT-WARN",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=300_000_000,  # 30.00% actual
            stated_commission_bps=3250,           # 32.50% declared mismatch
        )
        result = reconcile_statement(statement, [self.base_clause], [self.addendum_02])
        self.assertEqual(result.status, ReconciliationStatus.NEEDS_REVIEW)
        self.assertEqual(len(result.warnings), 1)

    def test_missing_reference_or_datetime_returns_incomplete(self) -> None:
        empty_ref = StatementInput(
            statement_reference="   ",
            contract_code="QS-2026-DEMO-01",
            resolution_date=date(2026, 3, 31),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=300_000_000,
        )
        res_ref = reconcile_statement(empty_ref, [self.base_clause], [self.addendum_02])
        self.assertEqual(res_ref.status, ReconciliationStatus.INCOMPLETE)

        dt_stmt = StatementInput(
            statement_reference="STMT-DT",
            contract_code="QS-2026-DEMO-01",
            resolution_date=datetime(2026, 3, 31, 9, 0),
            premium_paise=1_000_000_000,
            loss_paise=620_000_000,
            stated_commission_paise=300_000_000,
        )
        res_dt = reconcile_statement(dt_stmt, [self.base_clause], [self.addendum_02])
        self.assertEqual(res_dt.status, ReconciliationStatus.INCOMPLETE)


class TestReconciliationWithPersonAFixtures(unittest.TestCase):
    """Cross-slice checks against Person A's JSON fixtures on main."""

    FIXTURES_DIR = Path(__file__).parent / "fixtures" / "statements"

    def _load_statement_input(self, filename: str) -> StatementInput:
        raw = json.loads((self.FIXTURES_DIR / filename).read_text(encoding="utf-8"))
        totals: dict[str, int] = {"premium": 0, "loss": 0, "commission": 0}
        comm_bps: int | None = None
        for line in raw["lines"]:
            line_type = line["line_type"]
            totals[line_type] += line["amount_paise"]
            if line_type == "commission":
                comm_bps = line["rate_bps"]
        return StatementInput(
            statement_reference=raw["statement_ref"],
            contract_code=raw["contract_code"],
            resolution_date=date.fromisoformat(raw["period_end"]),
            currency=raw["currency"],
            premium_paise=totals["premium"],
            loss_paise=totals["loss"],
            stated_commission_paise=totals["commission"],
            stated_commission_bps=comm_bps,
        )

    def test_person_a_demo_overcharge_fixture(self) -> None:
        stmt = self._load_statement_input("demo_overcharge.json")
        base = ClauseRecord(
            id="demo-base-v1",
            contract_code="TL-DEMO-TREATY",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 3250},
            source_reference="Base Schedule Art. 7.1",
        )
        addendum = AddendumRecord(
            id="demo-add-02",
            contract_code="TL-DEMO-TREATY",
            addendum_code="ADD-2026-02",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"override_commission_bps": 3000},
            source_reference="Addendum No. 2 Sec. 3.2",
        )
        result = reconcile_statement(stmt, [base], [addendum])
        self.assertEqual(result.status, ReconciliationStatus.FAILED)
        self.assertEqual(result.overcharge_paise, 25_000_000)
        self.assertEqual(result.discrepancies[0].kind, DifferenceKind.OVERCHARGE)
        self.assertEqual(result.discrepancies[0].rate_diff_bps, 250)
        self.assertEqual(result.citations[0].addendum_code, "ADD-2026-02")

    def test_person_a_zero_amounts_and_minimal_fixtures(self) -> None:
        clause_25 = ClauseRecord(
            id="synth-c1",
            contract_code="TL-SYNTH-001",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 2500},
        )
        zero_res = reconcile_statement(
            self._load_statement_input("edge_zero_amounts.json"), [clause_25]
        )
        self.assertEqual(zero_res.status, ReconciliationStatus.PASSED)
        self.assertEqual(zero_res.overcharge_paise, 0)

        min_res = reconcile_statement(
            self._load_statement_input("valid_minimal.json"), [clause_25]
        )
        self.assertEqual(min_res.status, ReconciliationStatus.PASSED)
        self.assertEqual(min_res.overcharge_paise, 0)

    def test_person_a_negative_adjustment_fixture_returns_incomplete(self) -> None:
        clause_25 = ClauseRecord(
            id="synth-c1",
            contract_code="TL-SYNTH-001",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 2500},
        )
        neg_res = reconcile_statement(
            self._load_statement_input("edge_negative_adjustment.json"), [clause_25]
        )
        self.assertEqual(neg_res.status, ReconciliationStatus.INCOMPLETE)
        self.assertFalse(neg_res.has_discrepancy)


if __name__ == "__main__":
    unittest.main()
