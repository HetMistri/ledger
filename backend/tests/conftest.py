from __future__ import annotations

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.exceptions import models as exception_models  # noqa: F401
from app.ingestion.service import IngestionService
from app.ingestion.storage import PrivateBlobStore


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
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
