from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_blob_store
from app.config.settings import Settings, get_settings
from app.db.session import get_session
from app.ingestion.fixtures import load_statement_fixture
from app.ingestion.storage import sha256_hex
from app.main import app

V1_PATHS = {
    "/v1/exceptions",
    "/v1/query-drafts",
    "/v1/reconcile",
    "/v1/reconcile/{reconciliation_id}",
    "/v1/rule-versions/{version_id}/activate",
    "/v1/rules/approvals/{extraction_id}",
    "/v1/rules/extractions",
    "/v1/statements",
    "/v1/treaties",
}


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


def test_openapi_has_exactly_nine_v1_paths(client):
    paths = set(app.openapi()["paths"])
    assert {path for path in paths if path.startswith("/v1")} == V1_PATHS
    assert "/" in paths and "/health" in paths


def test_root_and_health_unauthenticated_in_bearer_mode(bearer_client):
    assert bearer_client.get("/").json() == {"status": "ok"}
    assert bearer_client.get("/health").json() == {"status": "ok"}


def test_bearer_mode_denies_by_default_and_enforces_roles(bearer_client):
    missing = bearer_client.post("/v1/statements", json={})
    assert missing.status_code == 401
    assert missing.json()["error"]["code"] == "unauthorized"

    invalid = bearer_client.post(
        "/v1/statements", json={}, headers={"Authorization": "Bearer wrong-token"}
    )
    assert invalid.status_code == 401

    analyst = {"Authorization": "Bearer analyst-token"}
    admin = {"Authorization": "Bearer admin-token"}
    forbidden = bearer_client.post("/v1/rule-versions/version-1/activate", headers=analyst)
    assert forbidden.status_code == 403
    assert forbidden.json()["error"]["code"] == "forbidden"

    allowed = bearer_client.post("/v1/rule-versions/version-1/activate", headers=admin)
    assert allowed.status_code == 501
    assert allowed.json()["error"]["code"] == "service_not_available"


def test_create_treaty_wires_ingestion_service(client):
    content = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
    response = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=content)
    assert response.status_code == 201
    body = response.json()
    assert body["sha256"] == sha256_hex(content)
    assert body["source_kind"] == "treaty_file"
    assert body["metadata"]["filename"] == "demo.pdf"
    assert body["created_at"] is not None

    repeat = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=content)
    assert repeat.status_code == 201
    assert repeat.json()["id"] == body["id"]

    traversal = client.post("/v1/treaties", params={"filename": "../evil.pdf"}, content=content)
    assert traversal.status_code == 400
    assert traversal.json()["error"]["code"] == "unsafe_filename"

    bad_type = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=b"\x00\x01\x02")
    assert bad_type.status_code == 415
    assert bad_type.json()["error"]["code"] == "invalid_file_type"


def test_create_statement_wires_ingestion_service_and_idempotency(client):
    payload = json.loads(load_statement_fixture("demo_overcharge"))
    first = client.post("/v1/statements", json=payload)
    assert first.status_code == 201
    created = first.json()
    assert created["statement_ref"] == "DEMO-2026-Q1"
    assert created["currency"] == "INR"
    assert created["lines"][2]["amount_paise"] == 325000000
    assert created["lines"][2]["rate_bps"] == 3250
    assert created["created_at"] is not None

    repeat = client.post("/v1/statements", json=payload)
    assert repeat.status_code == 200
    assert repeat.json()["id"] == created["id"]

    conflict = client.post(
        "/v1/statements", json={**payload, "lines": payload["lines"][:-1]}
    )
    assert conflict.status_code == 409
    assert conflict.json()["error"]["code"] == "statement_conflict"


@pytest.mark.parametrize(
    ("method", "path", "payload"),
    [
        ("post", "/v1/rules/extractions", {"raw_document_id": "doc-1", "payload": {"a": 1}}),
        ("post", "/v1/rules/approvals/draft-1", {"decision": "approve"}),
        ("post", "/v1/rule-versions/version-1/activate", None),
        ("post", "/v1/reconcile", {"statement_id": "stmt-1", "resolution_date": "2026-03-31"}),
        ("get", "/v1/reconcile/rec-1", None),
    ],
)
def test_b_c_ports_return_501_service_not_available(client, method, path, payload):
    response = getattr(client, method)(path, json=payload) if payload is not None else getattr(client, method)(path)
    assert response.status_code == 501
    body = response.json()
    assert body["error"]["code"] == "service_not_available"
    assert body["error"]["details"] == []


def test_exception_and_query_draft_endpoints_demo_overcharge(client):
    statement = client.post(
        "/v1/statements", json=json.loads(load_statement_fixture("demo_overcharge"))
    ).json()

    exception_request = {
        "reconciliation_id": "rec-demo-001",
        "statement_id": statement["id"],
        "exception_type": "commission_overcharge",
        "stated_amount_paise": 325000000,
        "computed_amount_paise": 300000000,
        "difference_paise": 25000000,
        "citation": {
            "clause_code": "COMMISSION-SLIDING-SCALE",
            "addendum_ref": "ADDENDUM-2026-01",
            "source_document_id": "raw-demo-001",
        },
    }
    created = client.post("/v1/exceptions", json=exception_request)
    assert created.status_code == 201
    body = created.json()
    assert body["difference_paise"] == 25000000
    assert body["status"] == "open"
    wording = body["query_draft"]["wording"]
    assert "stated 3250000 INR 00 paise" in wording
    assert "computed 3000000 INR 00 paise" in wording
    assert "Difference: 250000 INR 00 paise" in wording
    assert "ADDENDUM-2026-01" in wording

    again = client.post("/v1/query-drafts", json={"exception_id": body["id"]})
    assert again.status_code == 200
    assert again.json()["id"] == body["query_draft"]["id"]


def test_error_envelope_never_echoes_payload(client):
    secret_marker = "CONFIDENTIAL-CEDANT-DO-NOT-LEAK"
    payload = json.loads(load_statement_fixture("valid_minimal"))
    payload["lines"][0]["description"] = secret_marker
    payload["lines"][0]["amount_paise"] = 10.5
    response = client.post("/v1/statements", json=payload)
    assert response.status_code == 422
    body = response.json()
    assert body["error"]["code"] == "validation_error"
    assert any("amount_paise" in detail for detail in body["error"]["details"])
    assert secret_marker not in response.text

    unknown = client.get("/v1/missing")
    assert unknown.status_code == 404
    assert unknown.json()["error"]["code"] == "not_found"
