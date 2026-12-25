"""Engine edge cases from the audit's test-gap list."""

from __future__ import annotations

from dataclasses import replace
from datetime import date

import pytest

from app.engine.commission import calculate_commission
from app.engine.models import (
    AddendumRecord,
    ClauseRecord,
    MoneyValidationError,
    ReconciliationStatus,
    StatementInput,
)
from app.engine.reconcile import reconcile_statement
from app.engine.resolution import resolve_clause

AS_OF = date(2026, 3, 31)
CLAUSE = ClauseRecord(
    id="c1",
    contract_code="T1",
    clause_code="COMM",
    version_number=1,
    effective_from=date(2025, 1, 1),
    effective_to=None,
    fields={"commission_bps": 3000},
)
STATEMENT = StatementInput(
    statement_reference="S1",
    contract_code="T1",
    resolution_date=AS_OF,
    premium_paise=1_000_000,
    loss_paise=100_000,
    stated_commission_paise=300_000,
)


def addendum(start: date, end: date | None) -> AddendumRecord:
    return AddendumRecord(
        id="a1",
        contract_code="T1",
        addendum_code="A1",
        target_clause_code="COMM",
        version_number=1,
        effective_from=start,
        effective_to=end,
        source_order=1,
        override_fields={"commission_bps": 1000},
    )


def run(statement=STATEMENT, clauses=(CLAUSE,)):
    return reconcile_statement(
        statement=statement, clauses=clauses, addenda=(), target_clause_code="COMM"
    )


@pytest.mark.parametrize(
    "start,end",
    [(date(2026, 4, 1), None), (date(2025, 1, 1), date(2026, 3, 30))],
)
def test_addendum_outside_window_is_excluded(start, end):
    resolved = resolve_clause("T1", "COMM", AS_OF, [CLAUSE], [addendum(start, end)])
    assert resolved.applied_addenda == ()


def test_invalid_window_on_non_matching_record_is_ignored():
    other = replace(
        CLAUSE, id="c2", clause_code="OTHER", effective_to=date(2024, 1, 1)
    )
    assert resolve_clause("T1", "COMM", AS_OF, [CLAUSE, other]).base_clause.id == "c1"


def test_zero_premium_with_loss():
    resolved = resolve_clause("T1", "COMM", AS_OF, [CLAUSE])
    result = calculate_commission(resolved, premium_paise=0, loss_paise=5)
    assert result.commission_paise == 0
    assert result.loss_ratio_bps is None


def test_rate_above_100_percent_is_rejected():
    clause = replace(CLAUSE, fields={"commission_bps": 10001})
    resolved = resolve_clause("T1", "COMM", AS_OF, [clause])
    with pytest.raises(MoneyValidationError):
        calculate_commission(resolved, premium_paise=100)


def test_missing_clause_is_incomplete():
    assert run(clauses=()).status == ReconciliationStatus.INCOMPLETE


@pytest.mark.parametrize("value", [1.5, "100", True])
def test_non_integer_paise_is_incomplete(value):
    assert run(replace(STATEMENT, premium_paise=value)).status == ReconciliationStatus.INCOMPLETE


@pytest.mark.parametrize("field", ["stated_premium_paise", "stated_loss_paise"])
def test_stated_overrides_are_compared(field):
    result = run(replace(STATEMENT, **{field: 1}))
    assert result.status == ReconciliationStatus.FAILED
    assert [d.field for d in result.discrepancies] == [field.split("_")[1]]
