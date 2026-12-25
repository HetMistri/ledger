"""Tests for version resolution and addenda override precedence (C2)."""

from __future__ import annotations

import unittest
from datetime import date, datetime

from app.engine.models import (
    AddendumRecord,
    AmbiguousResolutionError,
    ClauseNotFoundError,
    ClauseRecord,
    ResolutionError,
)
from app.engine.resolution import resolve_clause


class TestVersionResolution(unittest.TestCase):
    def _base_clause(
        self,
        *,
        clause_id: str = "c-v1",
        version: int = 1,
        eff_from: date = date(2025, 1, 1),
        eff_to: date | None = None,
        rate_bps: int = 3250,
        active: bool = True,
    ) -> ClauseRecord:
        return ClauseRecord(
            id=clause_id,
            contract_code="QS-2026-DEMO-01",
            clause_code="COMM-SLIDING-01",
            version_number=version,
            effective_from=eff_from,
            effective_to=eff_to,
            fields={"base_commission_bps": rate_bps, "cap_bps": 4000},
            additive_fields={"exclusions": ["war"], "notes": {"base": "v1"}},
            rule_version_id=f"rv-{clause_id}",
            source_reference=f"Base Schedule v{version}",
            excerpt=f"Base clause v{version} commission {rate_bps} bps.",
            is_active_rule_version=active,
        )

    def test_selects_highest_active_clause_version_and_boundary_dates(self) -> None:
        v1 = self._base_clause(clause_id="c-v1", version=1, eff_from=date(2025, 1, 1))
        v2 = self._base_clause(
            clause_id="c-v2",
            version=2,
            eff_from=date(2026, 1, 1),
            eff_to=date(2026, 6, 30),
            rate_bps=3100,
        )
        v3_inactive = self._base_clause(
            clause_id="c-v3",
            version=3,
            eff_from=date(2026, 1, 1),
            rate_bps=2800,
            active=False,
        )

        # Before v2 starts -> v1
        res_before = resolve_clause(
            "QS-2026-DEMO-01", "COMM-SLIDING-01", date(2025, 12, 31), [v1, v2, v3_inactive]
        )
        self.assertEqual(res_before.base_clause.id, "c-v1")

        # Exact effective_from of v2 -> v2 (inactive v3 ignored)
        res_start = resolve_clause(
            "QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 1, 1), [v1, v2, v3_inactive]
        )
        self.assertEqual(res_start.base_clause.id, "c-v2")

        # Exact effective_to of v2 -> v2
        res_end = resolve_clause(
            "QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 6, 30), [v1, v2, v3_inactive]
        )
        self.assertEqual(res_end.base_clause.id, "c-v2")

        # Day after v2 expires -> falls back to open-ended v1
        res_after = resolve_clause(
            "QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 7, 1), [v1, v2, v3_inactive]
        )
        self.assertEqual(res_after.base_clause.id, "c-v1")

    def test_addenda_precedence_effective_from_then_version_then_source_order(self) -> None:
        base = self._base_clause()
        add_early = AddendumRecord(
            id="a1",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-1",
            target_clause_code="COMM-SLIDING-01",
            version_number=10,
            effective_from=date(2025, 6, 1),
            effective_to=None,
            source_order=99,
            override_fields={"override_commission_bps": 3200},
            additive_fields={"exclusions": ["nuclear"], "notes": {"a1": "early"}},
        )
        add_same_date_lower_ver = AddendumRecord(
            id="a2",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-2",
            target_clause_code="COMM-SLIDING-01",
            version_number=1,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=10,
            override_fields={"override_commission_bps": 3100},
            additive_fields={"exclusions": ["cyber"]},
        )
        add_same_date_ver_lower_order = AddendumRecord(
            id="a3",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-3",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=1,
            override_fields={"override_commission_bps": 3050},
        )
        add_winner = AddendumRecord(
            id="a4",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-4",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=2,
            override_fields={"override_commission_bps": 3000},
            additive_fields={"exclusions": ["pandemic"], "notes": {"a4": "winner"}},
        )

        # Feed addenda in reversed/arbitrary order to prove order independence.
        resolved = resolve_clause(
            "QS-2026-DEMO-01",
            "COMM-SLIDING-01",
            date(2026, 3, 31),
            [base],
            [add_winner, add_same_date_lower_ver, add_early, add_same_date_ver_lower_order],
        )

        self.assertEqual(resolved.effective_fields["override_commission_bps"], 3000)
        # Base non-overridden field preserved
        self.assertEqual(resolved.effective_fields["cap_bps"], 4000)
        # Additive list merged in precedence order
        self.assertEqual(
            resolved.effective_additive_fields["exclusions"],
            ["war", "nuclear", "cyber", "pandemic"],
        )
        # Additive dict merged recursively
        self.assertEqual(
            resolved.effective_additive_fields["notes"],
            {"base": "v1", "a1": "early", "a4": "winner"},
        )
        # Winning citation comes first, base clause last
        self.assertEqual(resolved.citations[0].addendum_code, "ADD-4")
        self.assertIsNone(resolved.citations[-1].addendum_code)

    def test_ambiguous_clause_version_tie_raises(self) -> None:
        v1a = self._base_clause(clause_id="c-1a", version=1)
        v1b = self._base_clause(clause_id="c-1b", version=1)
        with self.assertRaises(AmbiguousResolutionError):
            resolve_clause("QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 3, 31), [v1a, v1b])

    def test_ambiguous_addendum_tie_raises(self) -> None:
        base = self._base_clause()
        a1 = AddendumRecord(
            id="a1",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-A",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=1,
            override_fields={"override_commission_bps": 3000},
        )
        a2 = AddendumRecord(
            id="a2",
            contract_code="QS-2026-DEMO-01",
            addendum_code="ADD-B",
            target_clause_code="COMM-SLIDING-01",
            version_number=2,
            effective_from=date(2026, 1, 1),
            effective_to=None,
            source_order=1,
            override_fields={"override_commission_bps": 2950},
        )
        with self.assertRaises(AmbiguousResolutionError):
            resolve_clause("QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 3, 31), [base], [a1, a2])

    def test_missing_clause_and_invalid_period(self) -> None:
        with self.assertRaises(ClauseNotFoundError):
            resolve_clause("QS-2026-DEMO-01", "MISSING", date(2026, 3, 31), [])

        bad = self._base_clause(eff_from=date(2026, 6, 1), eff_to=date(2026, 1, 1))
        with self.assertRaises(ResolutionError):
            resolve_clause("QS-2026-DEMO-01", "COMM-SLIDING-01", date(2026, 3, 31), [bad])

    def test_rejects_datetime_instead_of_plain_date(self) -> None:
        base = self._base_clause()
        with self.assertRaises(ResolutionError):
            resolve_clause(
                "QS-2026-DEMO-01",
                "COMM-SLIDING-01",
                datetime(2026, 3, 31, 12, 0),
                [base],
            )


if __name__ == "__main__":
    unittest.main()
