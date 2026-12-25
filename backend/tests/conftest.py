from __future__ import annotations

import os

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.exceptions import models as exception_models  # noqa: F401
from app.ingestion.service import IngestionService
from app.ingestion.storage import PrivateBlobStore
from app.reconciliation import models as reconciliation_models  # noqa: F401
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
