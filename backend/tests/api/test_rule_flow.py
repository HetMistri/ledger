"""End-to-end: document -> drafts -> approval -> activation -> reconciliation."""

from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ingestion.fixtures import load_statement_fixture
from app.rules.models import RuleVersion
from app.rules.service import RulesService

PDF = b"%PDF-1.4\n1 0 obj\n<<>>\nendobj\n"
CONTRACT = "TL-DEMO-TREATY"


def upload_treaty(client) -> str:
    response = client.post("/v1/treaties", params={"filename": "demo.pdf"}, content=PDF)
    assert response.status_code == 201
    return response.json()["id"]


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
    response = client.post(
        "/v1/rules/extractions", json={"raw_document_id": document_id, "payload": payload}
    )
    assert response.status_code == 201, response.text
    return response.json()


def decide(client, draft_id, decision="approve"):
    return client.post(f"/v1/rules/approvals/{draft_id}", json={"decision": decision})


def activate(client, version_id):
    return client.post(f"/v1/rule-versions/{version_id}/activate")


def approve_and_activate(client, document_id, payload) -> str:
    draft = create_draft(client, document_id, payload)
    version_id = decide(client, draft["id"]).json()["rule_version_id"]
    assert activate(client, version_id).status_code == 200
    return version_id


def post_statement(client, **overrides) -> str:
    body = {**json.loads(load_statement_fixture("demo_overcharge")), **overrides}
    response = client.post("/v1/statements", json=body)
    assert response.status_code == 201, response.text
    return response.json()["id"]


def reconcile(client, statement_id):
    response = client.post(
        "/v1/reconcile", json={"statement_id": statement_id, "resolution_date": "2026-03-31"}
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_demo_overcharge_end_to_end(client):
    document_id = upload_treaty(client)
    approve_and_activate(client, document_id, clause_payload())
    approve_and_activate(client, document_id, addendum_payload())
    statement_id = post_statement(client)

    result = reconcile(client, statement_id)
    assert result["status"] == "failed"
    assert result["computed_amounts"]["commission"] == 300_000_000
    assert result["stated_amounts"]["commission"] == 325_000_000
    [difference] = result["discrepancies"]
    assert difference["exception_type"] == "commission_overcharge"
    assert difference["difference_paise"] == 25_000_000
    assert result["citations"][0] == {
        "clause_code": "COMM-SLIDING-01",
        "addendum_ref": "ADD-2026-02",
        "source_document_id": document_id,
    }

    fetched = client.get(f"/v1/reconcile/{result['id']}")
    assert fetched.status_code == 200
    assert fetched.json() == result
    assert reconcile(client, statement_id)["id"] == result["id"]

    exception = client.post(
        "/v1/exceptions",
        json={
            "reconciliation_id": result["id"],
            "statement_id": statement_id,
            "exception_type": difference["exception_type"],
            "stated_amount_paise": difference["stated_amount_paise"],
            "computed_amount_paise": difference["computed_amount_paise"],
            "difference_paise": difference["difference_paise"],
            "citation": result["citations"][0],
        },
    )
    assert exception.status_code == 201


def test_inactive_rules_are_ignored_and_history_is_kept(client):
    document_id = upload_treaty(client)
    approve_and_activate(client, document_id, clause_payload())
    draft = create_draft(client, document_id, addendum_payload())
    version_id = decide(client, draft["id"]).json()["rule_version_id"]
    statement_id = post_statement(client)

    before = reconcile(client, statement_id)
    assert before["status"] == "passed"

    assert activate(client, version_id).status_code == 200
    after = reconcile(client, statement_id)
    assert after["status"] == "failed"
    assert after["id"] != before["id"]
    assert client.get(f"/v1/reconcile/{before['id']}").json() == before


def test_reconcile_without_active_rules_is_incomplete(client):
    result = reconcile(client, post_statement(client))
    assert result["status"] == "incomplete"
    assert result["computed_amounts"] == {}


def test_missing_statement_line_is_not_treated_as_zero(client):
    lines = json.loads(load_statement_fixture("demo_overcharge"))["lines"]
    result = reconcile(client, post_statement(client, lines=[lines[0], lines[2]]))
    assert result["status"] == "incomplete"
    assert "loss" not in result["stated_amounts"]
    assert result["warnings"] == ["Statement has no loss line."]


def test_sliding_scale_without_approved_formula_is_not_guessed(client):
    document_id = upload_treaty(client)
    approve_and_activate(
        client, document_id, clause_payload(content={"commission_formula": "sliding_scale"})
    )
    result = reconcile(client, post_statement(client))
    assert result["status"] == "unable_to_determine"
    assert result["computed_amounts"] == {}


def test_approval_states_are_terminal(client):
    document_id = upload_treaty(client)
    approved = create_draft(client, document_id, clause_payload())
    rejected = create_draft(client, document_id, clause_payload(version=2))

    first = decide(client, approved["id"])
    assert first.json()["status"] == "approved"
    second = decide(client, rejected["id"], "reject")
    assert second.json()["status"] == "rejected"
    assert second.json()["rule_version_id"] is None

    for draft_id in (approved["id"], rejected["id"]):
        for decision in ("approve", "reject"):
            assert decide(client, draft_id, decision).status_code == 409

    # A rejected draft elsewhere does not block an approved version.
    assert activate(client, first.json()["rule_version_id"]).status_code == 200


def test_activation_is_idempotent_and_refuses_ties(client):
    document_id = upload_treaty(client)
    version_id = approve_and_activate(client, document_id, clause_payload())
    again = activate(client, version_id)
    assert again.status_code == 200
    assert again.json()["status"] == "active"

    duplicate = create_draft(client, document_id, clause_payload(content={"commission_bps": 1}))
    duplicate_id = decide(client, duplicate["id"]).json()["rule_version_id"]
    assert activate(client, duplicate_id).status_code == 409


def test_invalid_drafts_are_rejected_without_echoing_content(client):
    document_id = upload_treaty(client)
    for payload in (
        {},
        clause_payload(draft_type="other"),
        clause_payload(effective_from="not-a-date", source_text="SECRET-TEXT"),
    ):
        response = client.post(
            "/v1/rules/extractions", json={"raw_document_id": document_id, "payload": payload}
        )
        assert response.status_code == 422
        assert "SECRET-TEXT" not in response.text

    missing = client.post(
        "/v1/rules/extractions", json={"raw_document_id": "nope", "payload": clause_payload()}
    )
    assert missing.status_code == 404


def test_unknown_ids_return_404(client):
    assert client.get("/v1/reconcile/recon-missing").status_code == 404
    assert activate(client, "version-1").status_code == 404
    assert activate(client, "00000000-0000-0000-0000-000000000000").status_code == 404
    assert decide(client, "draft-1").status_code == 404
    response = client.post(
        "/v1/reconcile", json={"statement_id": "missing", "resolution_date": "2026-03-31"}
    )
    assert response.status_code == 404


@pytest.mark.parametrize("payload_factory", [clause_payload, addendum_payload])
@pytest.mark.parametrize("bad", [[1], "x", None])
def test_malformed_additive_fields_are_rejected_at_draft_time(client, payload_factory, bad):
    document_id = upload_treaty(client)
    response = client.post(
        "/v1/rules/extractions",
        json={
            "raw_document_id": document_id,
            "payload": payload_factory(content={"additive_fields": bad}),
        },
    )
    assert response.status_code == 422


@pytest.mark.parametrize(
    "payload",
    [clause_payload(version=2**40), addendum_payload(source_order=2**40)],
)
def test_integers_beyond_column_range_are_rejected(client, payload):
    document_id = upload_treaty(client)
    response = client.post(
        "/v1/rules/extractions", json={"raw_document_id": document_id, "payload": payload}
    )
    assert response.status_code == 422


def test_parallel_approvals_get_distinct_version_numbers(client, db_session):
    engine = db_session.get_bind()
    if engine.dialect.name != "postgresql":
        pytest.skip("needs PostgreSQL row concurrency (set TEST_DATABASE_URL)")
    document_id = upload_treaty(client)
    draft_ids = [
        create_draft(client, document_id, clause_payload(version=n))["id"] for n in range(8)
    ]

    def approve(draft_id):
        with Session(engine) as session:
            RulesService(session).decide_extraction(
                extraction_id=draft_id, decision="approve", actor_id="test"
            )

    with ThreadPoolExecutor(8) as pool:
        list(pool.map(approve, draft_ids))

    numbers = db_session.scalars(select(RuleVersion.version_number)).all()
    assert sorted(numbers) == list(range(1, 9))
