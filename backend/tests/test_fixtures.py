from __future__ import annotations

import pytest

from app.ingestion.errors import UnsafeFilenameError
from app.ingestion.fixtures import (
    list_statement_fixtures,
    load_statement_fixture,
    load_statement_fixture_model,
)
from app.ingestion.schemas import StatementDocument
from app.ingestion.storage import sha256_hex

EXPECTED_FIXTURES = (
    "demo_overcharge",
    "edge_empty_lines",
    "edge_negative_adjustment",
    "edge_zero_amounts",
    "valid_minimal",
)


def test_all_fixtures_listed_and_valid():
    assert list_statement_fixtures() == EXPECTED_FIXTURES
    for name in EXPECTED_FIXTURES:
        assert isinstance(load_statement_fixture_model(name), StatementDocument)


def test_demo_overcharge_fixture_exact_figures():
    doc = load_statement_fixture_model("demo_overcharge")
    assert doc.statement_ref == "DEMO-2026-Q1"
    assert doc.contract_code == "TL-DEMO-TREATY"
    assert doc.currency == "INR"
    assert doc.period_start.isoformat() == "2026-01-01"
    assert doc.period_end.isoformat() == "2026-03-31"
    lines = {line.line_type: line for line in doc.lines}
    assert lines["premium"].amount_paise == 1_000_000_000
    assert lines["commission"].amount_paise == 325_000_000
    assert lines["commission"].rate_bps == 3250
    required_commission_paise = lines["premium"].amount_paise * 3000 // 10000
    assert lines["commission"].amount_paise - required_commission_paise == 25_000_000


def test_fixture_loader_rejects_traversal_and_unknown():
    with pytest.raises(UnsafeFilenameError):
        load_statement_fixture("../pyproject.toml")
    with pytest.raises(UnsafeFilenameError):
        load_statement_fixture("does_not_exist")


def test_demo_fixture_ingests_via_service(service):
    payload = load_statement_fixture("demo_overcharge")
    raw, statement = service.ingest_statement_json(payload)
    assert raw.sha256 == sha256_hex(payload)
    assert statement.statement_ref == "DEMO-2026-Q1"
    assert statement.lines_json[2]["amount_paise"] == 325_000_000
