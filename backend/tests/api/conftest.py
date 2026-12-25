from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_blob_store
from app.config.settings import Settings, get_settings
from app.db.session import get_session
from app.main import app


@pytest.fixture
def client(db_session, blob_store, tmp_path):
    def _session():
        yield db_session

    def _settings() -> Settings:
        return Settings(PRIVATE_STORAGE_DIR=tmp_path / "api_blobs")

    get_settings.cache_clear()
    app.dependency_overrides[get_session] = _session
    app.dependency_overrides[get_blob_store] = lambda: blob_store
    app.dependency_overrides[get_settings] = _settings
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()


@pytest.fixture
def bearer_client(client, tmp_path):
    get_settings.cache_clear()
    app.dependency_overrides[get_settings] = lambda: Settings(
        PRIVATE_STORAGE_DIR=tmp_path / "api_blobs",
        TL_AUTH_MODE="bearer",
        TL_API_TOKEN_ANALYST="analyst-token",
        TL_API_TOKEN_ADMIN="admin-token",
    )
    return client
