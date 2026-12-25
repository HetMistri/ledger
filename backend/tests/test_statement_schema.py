from __future__ import annotations

import json

import pytest
from pydantic import ValidationError

from app.ingestion.schemas import EdgarReference, StatementDocument

BASE_STATEMENT = {
    "statement_ref": "SYNTH-001",
    "contract_code": "TL-SYNTH-001",
    "period_start": "2026-01-01",
    "period_end": "2026-03-31",
    "currency": "INR",
    "cedant_ref": "CEDANT-SYNTH-001",
    "lines": [
        {"line_type": "premium", "amount_paise": 1000000000, "rate_bps": None, "description": None},
        {"line_type": "commission", "amount_paise": 325000000, "rate_bps": 3250, "description": "Stated"},
    ],
}


def _payload(**overrides):
    return json.dumps({**BASE_STATEMENT, **overrides}).encode("utf-8")


def test_valid_statement_parses_exact_paise_and_bps():
    doc = StatementDocument.model_validate_json(_payload())
    assert doc.currency == "INR"
    assert doc.period_start.isoformat() == "2026-01-01"
    assert doc.period_end.isoformat() == "2026-03-31"
    assert doc.lines[0].amount_paise == 1_000_000_000
    assert doc.lines[0].rate_bps is None
    assert doc.lines[1].amount_paise == 325_000_000
    assert doc.lines[1].rate_bps == 3250


@pytest.mark.parametrize(
    "mutation",
    [
        {"lines": [{"line_type": "premium", "amount_paise": 100.5, "rate_bps": None, "description": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": "1000", "rate_bps": None, "description": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": True, "rate_bps": None, "description": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "rate_bps": 25.5, "description": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "rate_bps": False, "description": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "rate_bps": None, "description": 123}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "rate_bps": None, "description": None, "amount": 1}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "rate_bps": None}]},
        {"lines": [{"line_type": "premium", "amount_paise": 1000, "description": None}]},
        {"lines": [{"line_type": "premium", "rate_bps": None, "description": None}]},
        {"lines": [{"line_type": "premium_extra", "amount_paise": 1000, "rate_bps": None, "description": None}]},
        {"lines": [{"line_type": "claim", "amount_paise": 1000, "rate_bps": None, "description": None}]},
        {"currency": "USD"},
        {"currency": None},
        {"statement_ref": ""},
        {"contract_code": ""},
        {"cedant_ref": ""},
        {"period_start": "2026/01/01"},
        {"period_end": "2026-02-30"},
        {"period_end": "2025-12-31"},
        {"unexpected": "field"},
        {"lines": None},
    ],
)
def test_invalid_statement_fields_rejected(mutation):
    with pytest.raises(ValidationError):
        StatementDocument.model_validate_json(_payload(**mutation))


@pytest.mark.parametrize("missing", ["statement_ref", "contract_code", "period_start", "period_end", "currency", "cedant_ref", "lines"])
def test_missing_required_fields_rejected(missing):
    data = {key: value for key, value in BASE_STATEMENT.items() if key != missing}
    with pytest.raises(ValidationError):
        StatementDocument.model_validate_json(json.dumps(data).encode("utf-8"))


def test_non_json_constants_rejected():
    raw = _payload().replace(b"1000000000", b"NaN")
    with pytest.raises(ValidationError):
        StatementDocument.model_validate_json(raw)


def test_negative_and_zero_amounts_accepted_as_explicit_integers():
    doc = StatementDocument.model_validate_json(
        _payload(
            lines=[
                {"line_type": "premium", "amount_paise": 0, "rate_bps": 0, "description": ""},
                {"line_type": "commission", "amount_paise": -100, "rate_bps": -10, "description": None},
            ]
        )
    )
    assert doc.lines[0].amount_paise == 0
    assert doc.lines[1].amount_paise == -100
    assert doc.lines[1].rate_bps == -10


def test_empty_lines_accepted():
    assert StatementDocument.model_validate_json(_payload(lines=[])).lines == []


def test_edgar_reference_schema():
    ref = EdgarReference.model_validate(
        {"accession_number": "0000320193-26-000001", "cik": "0000320193", "filing_type": "10-K", "filing_date": "2026-01-15"}
    )
    assert ref.accession_number == "0000320193-26-000001"
    assert ref.filing_date.isoformat() == "2026-01-15"
    with pytest.raises(ValidationError):
        EdgarReference.model_validate({"cik": "0000320193"})
