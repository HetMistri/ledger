from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.exceptions.errors import StatementNotFoundError
from app.exceptions.schemas import (
    Citation,
    ExceptionCreateRequest,
    QueryDraftCreateRequest,
    format_paise_inr,
)
from app.exceptions.service import ExceptionService
from app.ingestion.fixtures import load_statement_fixture
from app.ingestion.service import IngestionService


@pytest.mark.parametrize(
    ("amount_paise", "expected"),
    [
        (0, "0 INR 00 paise"),
        (123, "1 INR 23 paise"),
        (25000000, "250000 INR 00 paise"),
        (-25000000, "-250000 INR 00 paise"),
    ],
)
def test_format_paise_inr_uses_integer_math(amount_paise, expected):
    assert format_paise_inr(amount_paise) == expected


def test_demo_overcharge_exception_and_query_draft(
    db_session, service: IngestionService, stored_overcharge
):
    raw, statement = service.ingest_statement_json(load_statement_fixture("demo_overcharge"))
    assert raw.sha256 is not None
    agent = ExceptionService(db_session, service)
    request = ExceptionCreateRequest(
        reconciliation_id=stored_overcharge(statement.id, raw.id),
        statement_id=statement.id,
        exception_type="commission_overcharge",
        stated_amount_paise=325000000,
        computed_amount_paise=300000000,
        difference_paise=25000000,
        citation=Citation(
            clause_code="COMMISSION-SLIDING-SCALE",
            addendum_ref="ADDENDUM-2026-01",
            source_document_id=raw.id,
        ),
    )

    result = agent.create_exception(request)
    assert result.difference_paise == 25000000
    assert result.query_draft.status == "draft"
    assert result.query_draft.statement_ref == "DEMO-2026-Q1"
    assert result.query_draft.cedant_ref == "CEDANT-DEMO-001"
    assert "stated 3250000 INR 00 paise" in result.query_draft.wording
    assert "computed 3000000 INR 00 paise" in result.query_draft.wording
    assert "Difference: 250000 INR 00 paise" in result.query_draft.wording

    repeat = agent.create_or_get_query_draft(QueryDraftCreateRequest(exception_id=result.id))
    assert repeat.id == result.query_draft.id
    assert repeat.wording == result.query_draft.wording


def test_difference_paise_must_equal_stated_minus_computed():
    with pytest.raises(ValidationError):
        ExceptionCreateRequest(
            reconciliation_id="rec-1",
            statement_id="stmt-1",
            exception_type="commission_overcharge",
            stated_amount_paise=325000000,
            computed_amount_paise=300000000,
            difference_paise=1,
            citation=Citation(clause_code="COMMISSION"),
        )


def test_citation_rejects_control_characters():
    with pytest.raises(ValidationError):
        Citation(clause_code="CLAUSE\nINJECTION")


def test_missing_statement_returns_404(db_session, service: IngestionService):
    agent = ExceptionService(db_session, service)
    with pytest.raises(StatementNotFoundError) as exc_info:
        agent.create_exception(
            ExceptionCreateRequest(
                reconciliation_id="rec-1",
                statement_id="00000000-0000-0000-0000-000000000000",
                exception_type="needs_review",
                stated_amount_paise=100,
                computed_amount_paise=0,
                difference_paise=100,
                citation=Citation(clause_code="CLAUSE"),
            )
        )
    assert exc_info.value.status_code == 404
