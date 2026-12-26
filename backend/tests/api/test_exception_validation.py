"""Exceptions must agree with the stored reconciliation they cite."""

from __future__ import annotations

import pytest

from tests.api.test_rule_flow import (
    addendum_payload,
    approve_and_activate,
    clause_payload,
    post_statement,
    reconcile,
    upload_treaty,
)


@pytest.fixture
def overcharge(client):
    document_id = upload_treaty(client)
    approve_and_activate(client, document_id, clause_payload())
    approve_and_activate(client, document_id, addendum_payload())
    result = reconcile(client, post_statement(client))
    [difference] = result["discrepancies"]
    return {
        "reconciliation_id": result["id"],
        "statement_id": result["statement_id"],
        "exception_type": difference["exception_type"],
        "stated_amount_paise": difference["stated_amount_paise"],
        "computed_amount_paise": difference["computed_amount_paise"],
        "difference_paise": difference["difference_paise"],
        "citation": result["citations"][0],
    }


def post(client, body):
    return client.post("/v1/exceptions", json=body)


def test_unknown_reconciliation_is_refused(client, overcharge):
    response = post(client, {**overcharge, "reconciliation_id": "recon-made-up"})
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "reconciliation_not_found"


def test_reconciliation_of_another_statement_is_refused(client, overcharge):
    other = post_statement(client, statement_ref="OTHER-REF")
    assert post(client, {**overcharge, "statement_id": other}).status_code == 422


@pytest.mark.parametrize(
    "change",
    [
        {"stated_amount_paise": 325_000_001, "difference_paise": 25_000_001},
        {"computed_amount_paise": 1, "difference_paise": 324_999_999},
        {"exception_type": "premium_mismatch"},
        {"exception_type": "needs_review", "stated_amount_paise": 7, "difference_paise": -299_999_993},
        {"citation": {"clause_code": "MADE-UP"}},
        {"citation": {"clause_code": "COMM-SLIDING-01", "addendum_ref": "ADD-MADE-UP"}},
        {"citation": {"clause_code": "COMM-SLIDING-01", "source_document_id": "made-up"}},
    ],
)
def test_claims_that_differ_from_the_result_are_refused(client, overcharge, change):
    response = post(client, {**overcharge, **change})
    assert response.status_code == 422, response.text
    assert response.json()["error"]["code"] == "invalid_discrepancy"


def test_omitted_citation_details_are_filled_from_the_result(client, overcharge):
    body = {**overcharge, "citation": {"clause_code": "COMM-SLIDING-01"}}
    response = post(client, body)
    assert response.status_code == 201, response.text
    assert response.json()["citation"] == overcharge["citation"]
    assert "ADD-2026-02" in response.json()["query_draft"]["wording"]


def test_passed_result_cannot_raise_an_exception(client, overcharge):
    document_id = upload_treaty(client)
    approve_and_activate(client, document_id, clause_payload(contract_code="CLEAN"))
    result = reconcile(client, post_statement(client, contract_code="CLEAN"))
    assert result["status"] == "passed"
    amount = result["stated_amounts"]["commission"]
    body = {
        "reconciliation_id": result["id"],
        "statement_id": result["statement_id"],
        "exception_type": "needs_review",
        "stated_amount_paise": amount,
        "computed_amount_paise": amount,
        "difference_paise": 0,
        "citation": result["citations"][0],
    }
    assert post(client, body).status_code == 422


def test_incomplete_result_can_be_sent_for_review(client):
    result = reconcile(client, post_statement(client))
    stated = result["stated_amounts"]["commission"]
    body = {
        "reconciliation_id": result["id"],
        "statement_id": result["statement_id"],
        "exception_type": "needs_review",
        "stated_amount_paise": stated,
        "computed_amount_paise": 0,
        "difference_paise": stated,
        "citation": {"clause_code": "COMM-SLIDING-01"},
    }
    assert result["status"] == "incomplete"
    assert post(client, body).status_code == 201
    invented = {**body, "citation": {"clause_code": "X", "addendum_ref": "ADD-MADE-UP"}}
    assert post(client, invented).status_code == 422


def test_raising_the_same_discrepancy_again_returns_the_first(client, overcharge):
    first = post(client, overcharge)
    again = post(client, {**overcharge, "citation": {"clause_code": "COMM-SLIDING-01"}})
    assert first.status_code == again.status_code == 201
    assert again.json()["id"] == first.json()["id"]
    assert again.json()["query_draft"]["id"] == first.json()["query_draft"]["id"]


def test_a_new_reconciliation_can_raise_its_own_exception(client, overcharge):
    first = post(client, overcharge).json()
    later = client.post(
        "/v1/reconcile",
        json={"statement_id": overcharge["statement_id"], "resolution_date": "2026-04-01"},
    ).json()
    second = post(client, {**overcharge, "reconciliation_id": later["id"]})
    assert second.status_code == 201, second.text
    assert second.json()["id"] != first["id"]
