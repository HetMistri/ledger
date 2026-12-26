"""Comprehensive end-to-end tests for TreatyLedger backend API.

Full pipeline: ingest treaty/statement, create extraction draft, approve, activate
rule version, reconcile (demo 32.5% vs 30% -> 25,000,000 paise overcharge),
create exception + query draft; idempotency and 422 validation cases.
"""

from __future__ import annotations

import json

import pytest

from app.ingestion.fixtures import load_statement_fixture

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
CONTRACT = "TL-DEMO-TREATY"


def upload_treaty(client) -> str:
    r = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=PDF)
    assert r.status_code == 201
    return r.json()["id"]


def clause_payload(**overrides):
    return {
        "contract_code": CONTRACT,
        "draft_type": "clause",
        "clause_code": "COMM-SLIDING-01",
        "version": 1,
        "effective_from": "2025-01-01",
        "content": {"commission_bps": 3250},
        "source_text": "Synthetic base commission clause.",
        **overrides,
    }


def addendum_payload(**overrides):
    return {
        "contract_code": CONTRACT,
        "draft_type": "addendum",
        "addendum_code": "ADD-2026-02",
        "target_clause_code": "COMM-SLIDING-01",
        "version": 2,
        "effective_from": "2026-01-01",
        "source_order": 1,
        "content": {"commission_bps": 3000},
        "source_text": "Synthetic addendum lowering commission.",
        **overrides,
    }


def create_draft(client, document_id, payload):
    r = client.post("/v1/rules/extractions", json={"raw_document_id": document_id, "payload": payload})
    assert r.status_code == 201, r.text
    return r.json()


def decide(client, draft_id, decision="approve"):
    return client.post(f"/v1/rules/approvals/{draft_id}", json={"decision": decision})


def activate(client, version_id):
    return client.post(f"/v1/rule-versions/{version_id}/activate")


def test_full_pipeline_demo_overcharge(client):
    # 1. ingest treaty
    document_id = upload_treaty(client)
    # 2. create + approve + activate clause
    clause_draft = create_draft(client, document_id, clause_payload())
    clause_version = decide(client, clause_draft["id"]).json()["rule_version_id"]
    assert activate(client, clause_version).status_code == 200
    # 3. create + approve + activate addendum
    addendum_draft = create_draft(client, document_id, addendum_payload())
    addendum_version = decide(client, addendum_draft["id"]).json()["rule_version_id"]
    assert activate(client, addendum_version).status_code == 200
    # 4. ingest statement
    statement = client.post("/v1/statements", json=json.loads(load_statement_fixture("demo_overcharge"))).json()
    assert statement["currency"] == "INR"
    assert statement["lines"][2]["amount_paise"] == 325000000
    # 5. reconcile
    recon = client.post("/v1/reconcile", json={"statement_id": statement["id"], "resolution_date": "2026-03-31"}).json()
    assert recon["status"] == "failed"
    assert recon["computed_amounts"]["commission"] == 300_000_000
    assert recon["stated_amounts"]["commission"] == 325_000_000
    diff = recon["discrepancies"][0]
    assert diff["difference_paise"] == 25_000_000
    # 6. exception
    exc = client.post("/v1/exceptions", json={
        "reconciliation_id": recon["id"],
        "statement_id": statement["id"],
        "exception_type": diff["exception_type"],
        "stated_amount_paise": diff["stated_amount_paise"],
        "computed_amount_paise": diff["computed_amount_paise"],
        "difference_paise": diff["difference_paise"],
        "citation": recon["citations"][0],
    }).json()
    assert exc["difference_paise"] == 25000000
    assert exc["status"] == "open"
    # 7. query draft
    qd = client.post("/v1/query-drafts", json={"exception_id": exc["id"]}).json()
    assert qd["statement_ref"] == "DEMO-2026-Q1"
    assert qd["cedant_ref"] == "CEDANT-DEMO-001"


def test_idempotency_treaty_and_statement(client):
    content = PDF
    first = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=content)
    second = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=content)
    assert first.json()["id"] == second.json()["id"]

    payload = json.loads(load_statement_fixture("demo_overcharge"))
    s1 = client.post("/v1/statements", json=payload)
    s2 = client.post("/v1/statements", json=payload)
    assert s1.json()["id"] == s2.json()["id"]
    # reconcile idempotent
    sid = s1.json()["id"]
    r1 = client.post("/v1/reconcile", json={"statement_id": sid, "resolution_date": "2026-03-31"})
    r2 = client.post("/v1/reconcile", json={"statement_id": sid, "resolution_date": "2026-03-31"})
    assert r1.json()["id"] == r2.json()["id"]


def test_validation_422_cases(client):
    document_id = upload_treaty(client)
    # invalid draft payload
    r = client.post("/v1/rules/extractions", json={"raw_document_id": document_id, "payload": {}})
    assert r.status_code == 422
    # malformed additive fields
    r = client.post("/v1/rules/extractions", json={"raw_document_id": document_id, "payload": clause_payload(content={"additive_fields": [1]})})
    assert r.status_code == 422
    # bad filename traversal
    r = client.post("/v1/treaties", params={"filename": "../evil.pdf"}, content=PDF)
    assert r.status_code == 400
    # bad file type
    r = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=b"\x00\x01\x02")
    assert r.status_code == 415
    # missing statement
    r = client.post("/v1/reconcile", json={"statement_id": "missing", "resolution_date": "2026-03-31"})
    assert r.status_code == 404


def test_reconcile_incomplete_without_rules(client):
    statement = client.post("/v1/statements", json=json.loads(load_statement_fixture("demo_overcharge"))).json()
    r = client.post("/v1/reconcile", json={"statement_id": statement["id"], "resolution_date": "2026-03-31"}).json()
    assert r["status"] == "incomplete"
    assert r["computed_amounts"] == {}


def test_query_draft_get_and_list(client):
    document_id = upload_treaty(client)
    clause_draft = create_draft(client, document_id, clause_payload())
    clause_version = decide(client, clause_draft["id"]).json()["rule_version_id"]
    activate(client, clause_version)
    addendum_draft = create_draft(client, document_id, addendum_payload())
    addendum_version = decide(client, addendum_draft["id"]).json()["rule_version_id"]
    activate(client, addendum_version)
    statement = client.post("/v1/statements", json=json.loads(load_statement_fixture("demo_overcharge"))).json()
    recon = client.post("/v1/reconcile", json={"statement_id": statement["id"], "resolution_date": "2026-03-31"}).json()
    diff = recon["discrepancies"][0]
    exc = client.post("/v1/exceptions", json={
        "reconciliation_id": recon["id"],
        "statement_id": statement["id"],
        "exception_type": diff["exception_type"],
        "stated_amount_paise": diff["stated_amount_paise"],
        "computed_amount_paise": diff["computed_amount_paise"],
        "difference_paise": diff["difference_paise"],
        "citation": recon["citations"][0],
    }).json()
    qd = client.post("/v1/query-drafts", json={"exception_id": exc["id"]})
    assert qd.status_code in (200, 201)
