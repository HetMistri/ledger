from __future__ import annotations

import os
from datetime import date

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.exceptions import models as exception_models  # noqa: F401
from app.ingestion.service import IngestionService
from app.ingestion.storage import PrivateBlobStore
from app.reconciliation import models as reconciliation_models
from app.rules import models as rule_models  # noqa: F401


@pytest.fixture
def db_session():
    # Set TEST_DATABASE_URL to a throwaway database to run against PostgreSQL.
    url = os.getenv("TEST_DATABASE_URL")
    if url:
        engine = create_engine(url)
    else:
        engine = create_engine(
            "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
        )
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys=ON"))
    Base.metadata.create_all(engine)
    try:
        with Session(engine) as session:
            yield session
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


@pytest.fixture
def blob_store(tmp_path):
    return PrivateBlobStore(tmp_path / "private_blobs")


@pytest.fixture
def service(db_session, blob_store):
    return IngestionService(db_session, blob_store)


@pytest.fixture
def stored_overcharge(db_session):
    """Store the demo overcharge result for a statement and return its id."""

    def _store(statement_id: str, source_document_id: str) -> str:
        record = reconciliation_models.ReconciliationRecord(
            id="recon-demo",
            statement_id=statement_id,
            resolution_date=date(2026, 3, 31),
            status="failed",
            computed_amounts={"commission": 300_000_000},
            stated_amounts={"commission": 325_000_000},
            discrepancies=[
                {
                    "exception_type": "commission_overcharge",
                    "stated_amount_paise": 325_000_000,
                    "computed_amount_paise": 300_000_000,
                }
            ],
            citations=[
                {
                    "clause_code": "COMMISSION-SLIDING-SCALE",
                    "addendum_ref": "ADDENDUM-2026-01",
                    "source_document_id": source_document_id,
                }
            ],
            warnings=[],
        )
        db_session.add(record)
        db_session.commit()
        return record.id

    return _store
