"""Unit tests for ExtractionService.create_extraction_draft_from_document.

LLMClient is mocked so no real network calls are made. The existing
create_extraction_draft (pre-validated payload path) is left untouched.
"""

from __future__ import annotations

import asyncio
from datetime import date
from unittest.mock import AsyncMock, patch

import pytest

from app.api.errors import ApiError
from app.db.models import RawDocument
from app.extraction.client import (
    LLMProviderError,
    LLMTimeoutError,
    LLMValidationError,
)
from app.extraction.schemas import (
    AddendumExtractionOutput,
    ClauseExtractionOutput,
    StatementExtractionOutput,
)
from app.extraction.service import ExtractionService


def _make_raw_document(db_session, document_id: str = "doc-1") -> str:
    raw = RawDocument(
        id=document_id,
        sha256="abc123",
        source_kind="treaty_file",
        content_type="application/pdf",
        size_bytes=100,
        storage_path="/tmp/doc.pdf",
        metadata_json={},
    )
    db_session.add(raw)
    db_session.commit()
    return document_id


def _make_llm_client(schema_instance):
    """Create a mock LLMClient whose extract_structured returns the given instance."""
    mock_client = AsyncMock()
    mock_client.extract_structured = AsyncMock(return_value=schema_instance)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    return mock_client


def _make_llm_client_error(exc: Exception):
    """Create a mock LLMClient whose extract_structured raises the given exception."""
    mock_client = AsyncMock()
    mock_client.extract_structured = AsyncMock(side_effect=exc)
    mock_client.__aenter__ = AsyncMock(return_value=mock_client)
    mock_client.__aexit__ = AsyncMock(return_value=None)
    return mock_client


def _run(coro):
    return asyncio.run(coro)


def _make_clause_output() -> ClauseExtractionOutput:
    return ClauseExtractionOutput(
        clause_code="CL-01",
        version=1,
        effective_from=date(2025, 1, 1),
        effective_to=None,
        content={"commission_bps": 3250},
        source_text="Synthetic clause text.",
        page_refs=["p1"],
    )


def _make_addendum_output() -> AddendumExtractionOutput:
    return AddendumExtractionOutput(
        addendum_code="ADD-01",
        target_clause_code="CL-01",
        version=1,
        effective_from=date(2026, 1, 1),
        effective_to=None,
        source_order=1,
        content={"commission_bps": 3000},
        source_text="Synthetic addendum text.",
        page_refs=["p2"],
    )


def _make_statement_output() -> StatementExtractionOutput:
    return StatementExtractionOutput(
        statement_reference="STMT-001",
        premium_paise=1000000000,
        loss_ratio_bps=3000,
        commission_rate_bps=1000,
        currency="INR",
        line_items=[],
    )


# ---------------------------------------------------------------------------
# Success paths
# ---------------------------------------------------------------------------


def test_clause_extraction_success(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    output = _make_clause_output()
    with patch(
        "app.extraction.service.LLMClient", return_value=_make_llm_client(output)
    ):
        result = _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="The clause text here.",
            )
        )
    assert result["status"] == "pending"
    assert result["raw_document_id"] == "doc-1"
    assert result["rule_version_id"] is None
    assert result["payload"]["contract_code"] == "TL-01"
    assert result["payload"]["draft_type"] == "clause"
    assert result["payload"]["clause_code"] == "CL-01"
    assert result["payload"]["version"] == 1
    assert result["payload"]["source_text"] == "Synthetic clause text."
    assert result["payload"]["page_refs"] == ["p1"]


def test_addendum_extraction_success(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    output = _make_addendum_output()
    with patch(
        "app.extraction.service.LLMClient", return_value=_make_llm_client(output)
    ):
        result = _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="addendum",
                document_text="The addendum text here.",
            )
        )
    assert result["status"] == "pending"
    assert result["payload"]["draft_type"] == "addendum"
    assert result["payload"]["target_clause_code"] == "CL-01"
    assert result["payload"]["source_order"] == 1
    assert result["payload"]["addendum_code"] == "ADD-01"


def test_statement_extraction_success(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    output = _make_statement_output()
    with patch(
        "app.extraction.service.LLMClient", return_value=_make_llm_client(output)
    ):
        result = _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="statement",
                document_text="The statement text here.",
            )
        )
    assert result["status"] == "pending"
    assert result["payload"]["draft_type"] == "statement"
    assert result["payload"]["statement_reference"] == "STMT-001"
    assert result["payload"]["premium_paise"] == 1000000000
    assert result["payload"]["currency"] == "INR"


# ---------------------------------------------------------------------------
# Input validation errors
# ---------------------------------------------------------------------------


def test_invalid_draft_type_raises_422(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="bogus",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 422
    assert exc.value.code == "validation_error"


def test_empty_document_text_raises_422(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="   ",
            )
        )
    assert exc.value.status_code == 422
    assert exc.value.code == "validation_error"


def test_missing_contract_code_raises_422(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="   ",
                draft_type="clause",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 422
    assert exc.value.code == "validation_error"


def test_missing_raw_document_raises_404(db_session):
    service = ExtractionService(db_session)
    with pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="nonexistent",
                contract_code="TL-01",
                draft_type="clause",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 404
    assert exc.value.code == "not_found"


# ---------------------------------------------------------------------------
# LLM error mapping (no document content echoed)
# ---------------------------------------------------------------------------


def test_llm_validation_error_maps_to_422(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with patch(
        "app.extraction.service.LLMClient",
        return_value=_make_llm_client_error(LLMValidationError("bad output")),
    ), pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="SECRET document text that must not leak.",
            )
        )
    assert exc.value.status_code == 422
    assert exc.value.code == "validation_error"
    # Never echo document content or raw exception text.
    assert "SECRET" not in str(exc.value)
    assert "bad output" not in str(exc.value)


def test_llm_provider_error_maps_to_502(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with patch(
        "app.extraction.service.LLMClient",
        return_value=_make_llm_client_error(LLMProviderError("provider down")),
    ), pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 502
    assert exc.value.code == "provider_error"


def test_llm_timeout_error_maps_to_502(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with patch(
        "app.extraction.service.LLMClient",
        return_value=_make_llm_client_error(LLMTimeoutError("timed out")),
    ), pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 502
    assert exc.value.code == "provider_error"


# ---------------------------------------------------------------------------
# Provider selection via LLM_PROVIDER env var
# ---------------------------------------------------------------------------


def test_provider_selection_respects_env_var(monkeypatch, db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    output = _make_clause_output()
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    with patch("app.extraction.service.create_llm_provider") as mock_factory:
        mock_factory.return_value = AsyncMock()
        with patch(
            "app.extraction.service.LLMClient", return_value=_make_llm_client(output)
        ):
            _run(
                service.create_extraction_draft_from_document(
                    raw_document_id="doc-1",
                    contract_code="TL-01",
                    draft_type="clause",
                    document_text="Some text.",
                )
            )
        mock_factory.assert_called_once_with()


def test_unknown_provider_raises_502(db_session):
    _make_raw_document(db_session)
    service = ExtractionService(db_session)
    with patch(
        "app.extraction.service.create_llm_provider",
        side_effect=LLMProviderError("Unknown LLM provider: 'bogus'"),
    ), pytest.raises(ApiError) as exc:
        _run(
            service.create_extraction_draft_from_document(
                raw_document_id="doc-1",
                contract_code="TL-01",
                draft_type="clause",
                document_text="Some text.",
            )
        )
    assert exc.value.status_code == 502
    assert exc.value.code == "provider_error"
