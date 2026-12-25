"""Approval gate and rule version activation (ADR-002, ADR-003).

    pending  -> approved | rejected    (both terminal)

Approving a clause or addendum draft creates an *inactive* rule version holding
that one node. Activation is a separate, explicit step.
"""

from __future__ import annotations

import uuid
from datetime import UTC, date, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.errors import ApiError
from app.extraction.service import draft_to_dict
from app.rules.models import AddendumNode, ClauseNode, ExtractionDraft, RuleVersion


def _parse_id(value: str, label: str) -> uuid.UUID:
    try:
        return uuid.UUID(value)
    except ValueError:
        raise ApiError(f"{label} not found", status_code=404, code="not_found") from None


def _conflict(message: str) -> ApiError:
    return ApiError(message, status_code=409, code="conflict")


def _windows_overlap(a: Any, b: Any) -> bool:
    return (a.effective_to is None or a.effective_to >= b.effective_from) and (
        b.effective_to is None or b.effective_to >= a.effective_from
    )


class RulesService:
    def __init__(self, session: Session) -> None:
        self.session = session

    def decide_extraction(
        self, *, extraction_id: str, decision: str, actor_id: str
    ) -> dict[str, Any]:
        draft = self.session.get(
            ExtractionDraft, _parse_id(extraction_id, "extraction draft"), with_for_update=True
        )
        if draft is None:
            raise ApiError("extraction draft not found", status_code=404, code="not_found")
        if draft.status != "pending":
            raise _conflict(f"extraction draft is already {draft.status}")

        now = datetime.now(UTC).replace(tzinfo=None)
        rule_version_id = None
        if decision == "approve":
            draft.status = "approved"
            draft.approved_at = now
            draft.approved_by = actor_id
            if draft.draft_type != "statement":
                rule_version_id = str(self._promote(draft).id)
        else:
            draft.status = "rejected"
            draft.rejected_at = now
        self.session.commit()
        self.session.refresh(draft)
        return draft_to_dict(draft, rule_version_id)

    def _promote(self, draft: ExtractionDraft) -> RuleVersion:
        payload = draft.extraction_payload
        effective_from = date.fromisoformat(payload["effective_from"])
        effective_to = (
            date.fromisoformat(payload["effective_to"]) if payload.get("effective_to") else None
        )
        if effective_to is not None and effective_to < effective_from:
            raise _conflict("effective_to precedes effective_from")
        self._lock_contract(draft.contract_code)
        latest = self.session.scalar(
            select(func.max(RuleVersion.version_number)).where(
                RuleVersion.contract_code == draft.contract_code
            )
        )
        version = RuleVersion(
            id=uuid.uuid4(),
            contract_code=draft.contract_code,
            version_number=(latest or 0) + 1,
            effective_from=effective_from,
            effective_to=effective_to,
            source_extraction_draft_id=draft.id,
            is_active=False,
        )
        self.session.add(version)
        self.session.flush()

        common = {
            "rule_version_id": version.id,
            "version": payload["version"],
            "content": payload["content"],
            "effective_from": effective_from,
            "effective_to": effective_to,
        }
        if draft.draft_type == "clause":
            self.session.add(ClauseNode(clause_code=payload["clause_code"], **common))
        else:
            self.session.add(
                AddendumNode(
                    addendum_code=payload.get("addendum_code") or f"ADD-{str(draft.id)[:8]}",
                    target_clause_code=payload["target_clause_code"],
                    source_order=payload["source_order"],
                    **common,
                )
            )
        return version

    def _lock_contract(self, contract_code: str) -> None:
        """Serialise version numbering for one contract until the commit."""
        # A new contract has no rows to lock. SQLite already allows one writer.
        if self.session.get_bind().dialect.name == "postgresql":
            self.session.execute(
                select(func.pg_advisory_xact_lock(func.hashtext(contract_code)))
            )

    def activate(self, *, version_id: str, actor_id: str) -> dict[str, Any]:
        vid = _parse_id(version_id, "rule version")
        version = self.session.get(RuleVersion, vid)
        if version is None:
            raise ApiError("rule version not found", status_code=404, code="not_found")
        # Lock the contract's versions so concurrent activations are serialised.
        self.session.scalars(
            select(RuleVersion)
            .where(RuleVersion.contract_code == version.contract_code)
            .with_for_update()
        ).all()
        self.session.refresh(version)

        if not version.is_active:
            draft = self.session.get(ExtractionDraft, version.source_extraction_draft_id)
            if draft is None or draft.status != "approved":
                raise _conflict("activation requires an approved extraction draft")
            self._reject_tie(version)
            version.is_active = True
            version.activated_at = datetime.now(UTC).replace(tzinfo=None)
            version.activated_by = actor_id
            self.session.commit()
            self.session.refresh(version)

        return {
            "id": str(version.id),
            "contract_code": version.contract_code,
            "version_number": version.version_number,
            "status": "active",
            "activated_at": version.activated_at.isoformat() if version.activated_at else None,
        }

    def _reject_tie(self, version: RuleVersion) -> None:
        """Refuse an activation that would make ADR-002 resolution ambiguous."""
        active = select(RuleVersion.id).where(
            RuleVersion.contract_code == version.contract_code, RuleVersion.is_active.is_(True)
        )
        for clause in version.clauses:
            others = self.session.scalars(
                select(ClauseNode).where(
                    ClauseNode.rule_version_id.in_(active),
                    ClauseNode.clause_code == clause.clause_code,
                    ClauseNode.version == clause.version,
                )
            )
            if any(_windows_overlap(clause, other) for other in others):
                raise _conflict("an active clause with the same code and version already exists")
        for addendum in version.addenda:
            others_addenda = self.session.scalars(
                select(AddendumNode).where(
                    AddendumNode.rule_version_id.in_(active),
                    AddendumNode.target_clause_code == addendum.target_clause_code,
                    AddendumNode.effective_from == addendum.effective_from,
                    AddendumNode.version == addendum.version,
                    AddendumNode.source_order == addendum.source_order,
                )
            )
            if others_addenda.first() is not None:
                raise _conflict("an active addendum with the same precedence already exists")
