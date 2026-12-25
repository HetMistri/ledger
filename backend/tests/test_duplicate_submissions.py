"""Identical submissions that race each other must not fail."""

from __future__ import annotations

import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import RawDocument, Statement
from app.ingestion.fixtures import load_statement_fixture
from app.ingestion.service import IngestionService
from app.ingestion.storage import PrivateBlobStore

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"


def lose_the_race(monkeypatch, store, rival_submission):
    """Run a rival submission after the duplicate check but before the insert."""
    original = store.store

    def store_after_rival(content):
        monkeypatch.setattr(store, "store", original)
        rival_submission()
        return original(content)

    monkeypatch.setattr(store, "store", store_after_rival)


def count(session, model) -> int:
    return session.scalar(select(func.count()).select_from(model))


def test_treaty_upload_that_loses_the_race_returns_the_winner(
    monkeypatch, db_session, blob_store, service
):
    winner = []
    lose_the_race(
        monkeypatch,
        blob_store,
        lambda: winner.append(service.ingest_treaty_file("a.pdf", PDF).id),
    )

    assert service.ingest_treaty_file("a.pdf", PDF).id == winner[0]
    assert count(db_session, RawDocument) == 1


def test_statement_that_loses_the_race_returns_the_winner(
    monkeypatch, db_session, blob_store, service
):
    payload = load_statement_fixture("demo_overcharge")
    winner = []
    lose_the_race(
        monkeypatch,
        blob_store,
        lambda: winner.append(service.ingest_statement_json(payload)[1].id),
    )

    _, statement = service.ingest_statement_json(payload)

    assert statement.id == winner[0]
    assert count(db_session, RawDocument) == 1
    assert count(db_session, Statement) == 1


def test_store_tolerates_a_rival_holding_the_target(monkeypatch, blob_store):
    def replace_while_target_is_open(source, target):
        target.write_bytes(source.read_bytes())
        raise PermissionError("target is in use")

    monkeypatch.setattr(os, "replace", replace_while_target_is_open)

    blob = blob_store.store(PDF)

    assert blob_store.read(blob.storage_path) == PDF
    assert [p.name for p in blob_store.root.iterdir()] == [blob.sha256]


def test_store_still_reports_a_failed_write(monkeypatch, blob_store):
    def fail(source, target):
        raise PermissionError("disk is read-only")

    monkeypatch.setattr(os, "replace", fail)

    with pytest.raises(PermissionError):
        blob_store.store(PDF)
    assert list(blob_store.root.iterdir()) == []


def test_parallel_identical_statements_all_succeed(db_session, tmp_path):
    engine = db_session.get_bind()
    if engine.dialect.name != "postgresql":
        pytest.skip("needs PostgreSQL concurrency (set TEST_DATABASE_URL)")
    payload = load_statement_fixture("demo_overcharge")
    store = PrivateBlobStore(tmp_path / "blobs")

    def ingest(_):
        with Session(engine) as session:
            return IngestionService(session, store).ingest_statement_json(payload)[1].id

    with ThreadPoolExecutor(8) as pool:
        ids = set(pool.map(ingest, range(8)))

    assert len(ids) == 1
