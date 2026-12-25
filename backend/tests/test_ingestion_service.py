from __future__ import annotations

import json
import socket

import pytest
from sqlalchemy import func, select

from app.db.models import RawDocument, Statement
from app.ingestion.errors import (
    InvalidFileTypeError,
    InvalidStatementError,
    StatementConflictError,
    UnsafeFilenameError,
)
from app.ingestion.service import IngestionService
from app.ingestion.storage import sha256_hex

PDF = b"%PDF-1.7\nsynthetic treaty text\n%%EOF\n"
TXT = b"Synthetic addendum number one.\n"


def test_ingest_statement_json_persists_exact_paise(service: IngestionService, blob_store, db_session):
    payload = json.dumps(
        {
            "statement_ref": "STMT-1",
            "contract_code": "TL-001",
            "period_start": "2026-01-01",
            "period_end": "2026-03-31",
            "currency": "INR",
            "cedant_ref": "CEDANT-001",
            "lines": [
                {"line_type": "premium", "amount_paise": 1_000_000_000, "rate_bps": None, "description": None},
                {"line_type": "commission", "amount_paise": 325_000_000, "rate_bps": 3250, "description": None},
            ],
        }
    ).encode("utf-8")
    raw, statement = service.ingest_statement_json(payload)

    assert raw.source_kind == "statement_json"
    assert raw.sha256 == sha256_hex(payload)
    assert raw.content_type == "application/json"
    assert raw.metadata_json["currency"] == "INR"
    assert blob_store.read(raw.storage_path) == payload
    assert statement.raw_document_id == raw.id
    assert statement.lines_json[0]["amount_paise"] == 1_000_000_000
    assert statement.lines_json[1]["rate_bps"] == 3250
    assert db_session.scalar(select(func.count()).select_from(RawDocument)) == 1
    assert db_session.scalar(select(func.count()).select_from(Statement)) == 1


def test_statement_ingestion_is_idempotent(service: IngestionService, db_session):
    payload = json.dumps(
        {
            "statement_ref": "STMT-IDEM",
            "contract_code": "TL-001",
            "period_start": "2026-01-01",
            "period_end": "2026-03-31",
            "currency": "INR",
            "cedant_ref": "CEDANT-001",
            "lines": [],
        }
    ).encode("utf-8")
    first = service.ingest_statement_json(payload)
    second = service.ingest_statement_json(payload)
    assert first[0].id == second[0].id
    assert first[1].id == second[1].id
    assert db_session.scalar(select(func.count()).select_from(RawDocument)) == 1
    assert db_session.scalar(select(func.count()).select_from(Statement)) == 1


def test_conflicting_statement_with_same_ref_rejected(service: IngestionService):
    base = {
        "statement_ref": "STMT-CONFLICT",
        "contract_code": "TL-001",
        "period_start": "2026-01-01",
        "period_end": "2026-03-31",
        "currency": "INR",
        "cedant_ref": "CEDANT-001",
        "lines": [],
    }
    service.ingest_statement_json(json.dumps(base).encode("utf-8"))
    changed = {**base, "lines": [{"line_type": "premium", "amount_paise": 1, "rate_bps": None, "description": None}]}
    with pytest.raises(StatementConflictError):
        service.ingest_statement_json(json.dumps(changed).encode("utf-8"))


def test_invalid_statement_rejected_without_echoing_content(service: IngestionService, db_session):
    secret_marker = "CONFIDENTIAL_CEDANT_MARKER"
    payload = json.dumps(
        {
            "statement_ref": secret_marker,
            "contract_code": "TL-001",
            "period_start": "2026-01-01",
            "period_end": "2026-03-31",
            "currency": "INR",
            "cedant_ref": "CEDANT-001",
            "lines": [{"line_type": "premium", "amount_paise": 12.5, "rate_bps": None, "description": None}],
        }
    ).encode("utf-8")
    with pytest.raises(InvalidStatementError) as exc_info:
        service.ingest_statement_json(payload)
    assert secret_marker not in str(exc_info.value)
    assert "amount_paise" in str(exc_info.value)
    assert "12.5" not in str(exc_info.value)
    assert db_session.scalar(select(func.count()).select_from(RawDocument)) == 0


def test_ingest_treaty_file_stores_raw_with_checksum(service: IngestionService, blob_store, db_session):
    raw = service.ingest_treaty_file("treaty_2026.pdf", PDF)
    assert raw.source_kind == "treaty_file"
    assert raw.sha256 == sha256_hex(PDF)
    assert raw.content_type == "application/pdf"
    assert raw.metadata_json["filename"] == "treaty_2026.pdf"
    assert blob_store.read(raw.storage_path) == PDF

    duplicate = service.ingest_treaty_file("copy.pdf", PDF)
    assert duplicate.id == raw.id
    assert db_session.scalar(select(func.count()).select_from(RawDocument)) == 1


def test_ingest_treaty_file_rejects_bad_type_and_size(service: IngestionService):
    with pytest.raises(InvalidFileTypeError):
        service.ingest_treaty_file("spoof.pdf", b"\x00binary")
    with pytest.raises(UnsafeFilenameError):
        service.ingest_treaty_file("../evil.pdf", PDF)


def test_ingest_edgar_reference_is_reference_only(service: IngestionService, blob_store, monkeypatch):
    def _no_network(*args, **kwargs):
        raise AssertionError("EDGAR ingestion must not open network connections")

    monkeypatch.setattr(socket, "socket", _no_network)
    reference = {
        "accession_number": "0000320193-26-000001",
        "cik": "0000320193",
        "filing_type": "10-K",
        "filing_date": "2026-01-15",
    }
    raw = service.ingest_edgar_reference(reference)
    assert raw.source_kind == "edgar_reference"
    assert raw.content_type == "application/json"
    assert raw.metadata_json["accession_number"] == reference["accession_number"]
    assert json.loads(blob_store.read(raw.storage_path))["filing_type"] == "10-K"

    duplicate = service.ingest_edgar_reference(dict(reversed(list(reference.items()))))
    assert duplicate.id == raw.id


def test_ingest_edgar_reference_rejects_invalid_input(service: IngestionService):
    from app.ingestion.errors import InvalidEdgarReferenceError

    with pytest.raises(InvalidEdgarReferenceError):
        service.ingest_edgar_reference({"cik": "0000320193"})


def test_get_statement_returns_persisted_record(service: IngestionService):
    payload = json.dumps(
        {
            "statement_ref": "GET-1",
            "contract_code": "TL-001",
            "period_start": "2026-01-01",
            "period_end": "2026-03-31",
            "currency": "INR",
            "cedant_ref": "CEDANT-001",
            "lines": [],
        }
    ).encode("utf-8")
    _, statement = service.ingest_statement_json(payload)
    fetched = service.get_statement(statement.id)
    assert fetched is not None and fetched.statement_ref == "GET-1"
    assert service.get_statement("missing-id") is None
