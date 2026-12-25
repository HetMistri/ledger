"""Tests for deterministic commission calculation (C3)."""

from __future__ import annotations

import unittest
from datetime import date

from app.engine.commission import calculate_commission
from app.engine.models import (
    AddendumRecord,
    ClauseRecord,
    CommissionFormulaNotConfiguredError,
    MoneyValidationError,
    ResolutionError,
)
from app.engine.resolution import resolve_clause


class TestCommissionCalculation(unittest.TestCase):
    def test_addendum_override_commission_exact_paise(self) -> None:
        base = ClauseRecord(
            id="c1",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 3250},
        )
        addendum = AddendumRecord(
            id="a2",
            contract_code="QS-2026-01",
            addendum_code="ADD-2026-02",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"override_commission_bps": 3000},
        )
        resolved = resolve_clause(
            "QS-2026-01", "COMM-SLIDING-01", date(2026, 3, 31), [base], [addendum]
        )
        result = calculate_commission(
            resolved, premium_paise=1_000_000_000, loss_paise=620_000_000
        )
        self.assertEqual(result.rate_bps, 3000)
        self.assertEqual(result.commission_paise, 300_000_000)
        self.assertEqual(result.loss_ratio_bps, 6200)
        self.assertEqual(result.citations[0].addendum_code, "ADD-2026-02")

    def test_sliding_scale_without_approved_formula_raises(self) -> None:
        clause = ClauseRecord(
            id="c-slide",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={"commission_formula": "sliding_scale"},
        )
        resolved = resolve_clause("QS-2026-01", "COMM-SLIDING-01", date(2026, 3, 31), [clause])
        with self.assertRaises(CommissionFormulaNotConfiguredError):
            calculate_commission(resolved, premium_paise=1_000_000_000, loss_paise=620_000_000)

    def test_rejects_float_rate_and_missing_rate(self) -> None:
        float_clause = ClauseRecord(
            id="c-float",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={"commission_bps": 30.0},
        )
        resolved_float = resolve_clause(
            "QS-2026-01", "COMM-SLIDING-01", date(2026, 3, 31), [float_clause]
        )
        with self.assertRaises(MoneyValidationError):
            calculate_commission(resolved_float, premium_paise=1_000_000_000)

        missing_clause = ClauseRecord(
            id="c-missing",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            fields={},
        )
        resolved_missing = resolve_clause(
            "QS-2026-01", "COMM-SLIDING-01", date(2026, 3, 31), [missing_clause]
        )
        with self.assertRaises(ResolutionError):
            calculate_commission(resolved_missing, premium_paise=1_000_000_000)

    def test_newer_addendum_commission_bps_overrides_older_override_key(self) -> None:
        base = ClauseRecord(
            id="c1",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 3250},
        )
        older_add = AddendumRecord(
            id="a1",
            contract_code="QS-2026-01",
            addendum_code="ADD-1",
            target_clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 6, 1),
            effective_to=None,
            source_order=1,
            override_fields={"override_commission_bps": 3100},
        )
        newer_add = AddendumRecord(
            id="a2",
            contract_code="QS-2026-01",
            addendum_code="ADD-2",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"commission_bps": 3000},
        )
        resolved = resolve_clause(
            "QS-2026-01",
            "COMM-SLIDING-01",
            date(2026, 3, 31),
            [base],
            [older_add, newer_add],
        )
        result = calculate_commission(resolved, premium_paise=1_000_000_000)
        self.assertEqual(result.rate_bps, 3000)
        self.assertEqual(result.commission_paise, 300_000_000)

    def test_newer_addendum_sliding_scale_is_not_masked_by_older_override(self) -> None:
        base = ClauseRecord(
            id="c1",
            contract_code="QS-2026-01",
            clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 1, 1),
            effective_to=None,
            fields={"base_commission_bps": 3250},
        )
        older_add = AddendumRecord(
            id="a1",
            contract_code="QS-2026-01",
            addendum_code="ADD-1",
            target_clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2025, 6, 1),
            effective_to=None,
            source_order=1,
            override_fields={"override_commission_bps": 3100},
        )
        newer_sliding = AddendumRecord(
            id="a2",
            contract_code="QS-2026-01",
            addendum_code="ADD-2",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"commission_formula": "sliding_scale"},
        )
        resolved = resolve_clause(
            "QS-2026-01",
            "COMM-SLIDING-01",
            date(2026, 3, 31),
            [base],
            [older_add, newer_sliding],
        )
        with self.assertRaises(CommissionFormulaNotConfiguredError):
            calculate_commission(resolved, premium_paise=1_000_000_000, loss_paise=620_000_000)


if __name__ == "__main__":
    unittest.main()
