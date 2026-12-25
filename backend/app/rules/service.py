"""Service layer for the TreatyLedger rule graph.

Implements the extraction-draft approval state machine and RuleVersion
activation with precondition checks, per ADR-003 (Approval Gate) and
ADR-002 (Version Resolution).

Approval state machine (ExtractionDraft):
    pending  -> approved : allowed (human actor); terminal
    pending  -> rejected : allowed (human actor); terminal
    approved -> any      : BLOCKED (terminal)
    rejected -> any      : BLOCKED (terminal)
"""

from __future__ import annotations

import uuid
from datetime import date, datetime, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.rules.models import (
    AddendumNode,
    ClauseNode,
    ExtractionDraft,
    RuleVersion,
)
from app.rules.schemas import (
    ApprovalTransitionResponse,
    RuleVersionActivateResponse,
    RuleVersionRead,
)


class RulesService:
    """Service implementing the rule-graph approval state machine."""

    async def approve_extraction_draft(
        self,
        extraction_id: str | uuid.UUID,
        approved_by: str,
        session: AsyncSession,
    ) -> ApprovalTransitionResponse:
        """Transition a pending draft to ``approved`` (terminal)."""
        draft = await self._get_draft(extraction_id, session)
        if draft.status != "pending":
            raise ValueError(
                f"Cannot approve extraction draft in status {draft.status!r}; "
                "only 'pending' drafts may be approved."
            )

        previous = draft.status
        draft.status = "approved"
        draft.approved_at = datetime.now(timezone.utc)
        draft.approved_by = approved_by
        await session.flush()
        await session.refresh(draft)

        return ApprovalTransitionResponse(
            extraction_id=draft.id,
            previous_status=previous,
            new_status="approved",
            message="Extraction draft approved.",
        )

    async def reject_extraction_draft(
        self,
        extraction_id: str | uuid.UUID,
        rejection_reason: str,
        session: AsyncSession,
    ) -> ApprovalTransitionResponse:
        """Transition a pending draft to ``rejected`` (terminal)."""
        draft = await self._get_draft(extraction_id, session)
        if draft.status != "pending":
            raise ValueError(
                f"Cannot reject extraction draft in status {draft.status!r}; "
                "only 'pending' drafts may be rejected."
            )

        previous = draft.status
        draft.status = "rejected"
        draft.rejected_at = datetime.now(timezone.utc)
        draft.rejection_reason = rejection_reason
        await session.flush()
        await session.refresh(draft)

        return ApprovalTransitionResponse(
            extraction_id=draft.id,
            previous_status=previous,
            new_status="rejected",
            message="Extraction draft rejected.",
        )

    async def promote_to_rule_version(
        self,
        extraction_id: str | uuid.UUID,
        session: AsyncSession,
    ) -> RuleVersionRead:
        """Create a RuleVersion from an approved extraction draft."""
        draft = await self._get_draft(extraction_id, session)
        if draft.status != "approved":
            raise ValueError(
                "Cannot promote extraction draft to a rule version unless it "
                f"is 'approved' (current status: {draft.status!r})."
            )

        payload: dict[str, Any] = draft.extraction_payload or {}
        draft_type = draft.draft_type

        version_number = int(payload.get("version", 1))
        effective_from_raw = payload.get("effective_from")
        effective_from = (
            date.fromisoformat(effective_from_raw)
            if isinstance(effective_from_raw, str)
            else (effective_from_raw or date.today())
        )
        effective_to_raw = payload.get("effective_to")
        effective_to = (
            date.fromisoformat(effective_to_raw)
            if isinstance(effective_to_raw, str)
            else effective_to_raw
        )

        rule_version = RuleVersion(
            contract_code=draft.contract_code,
            version_number=version_number,
            effective_from=effective_from,
            effective_to=effective_to,
            source_extraction_draft_id=draft.id,
            is_active=False,
        )
        session.add(rule_version)
        await session.flush()
        await session.refresh(rule_version)

        # Create child nodes based on draft type.
        if draft_type == "clause":
            clause = ClauseNode(
                rule_version_id=rule_version.id,
                clause_code=str(payload.get("clause_code", "")),
                version=int(payload.get("version", 1)),
                content=payload.get("content", {}) or {},
                effective_from=effective_from,
                effective_to=effective_to,
            )
            session.add(clause)
        elif draft_type == "addendum":
            addendum = AddendumNode(
                rule_version_id=rule_version.id,
                target_clause_code=str(payload.get("target_clause_code", "")),
                version=int(payload.get("version", 1)),
                source_order=int(payload.get("source_order", 0)),
                content=payload.get("content", {}) or {},
                effective_from=effective_from,
                effective_to=effective_to,
            )
            session.add(addendum)

        await session.flush()
        await session.refresh(rule_version)
        return RuleVersionRead.model_validate(rule_version)

    async def activate_rule_version(
        self,
        version_id: str | uuid.UUID,
        session: AsyncSession,
    ) -> RuleVersionActivateResponse:
        """Activate a rule version after verifying all related drafts approved."""
        vid = (
            version_id
            if isinstance(version_id, uuid.UUID)
            else uuid.UUID(str(version_id))
        )
        rule_version = await session.get(RuleVersion, vid)
        if rule_version is None:
            raise ValueError(f"RuleVersion not found: {vid}")

        # Precondition: every extraction draft for this contract must be
        # approved (no pending or rejected drafts).
        stmt = select(ExtractionDraft).where(
            ExtractionDraft.contract_code == rule_version.contract_code
        )
        result = await session.execute(stmt)
        drafts = result.scalars().all()
        for draft in drafts:
            if draft.status != "approved":
                raise ValueError(
                    "Activation blocked: extraction draft "
                    f"{draft.id} is in status {draft.status!r}; "
                    "all related drafts must be 'approved'."
                )

        # Deactivate any previously active rule version for the same contract.
        await session.execute(
            update(RuleVersion)
            .where(
                RuleVersion.contract_code == rule_version.contract_code,
                RuleVersion.is_active.is_(True),
                RuleVersion.id != rule_version.id,
            )
            .values(is_active=False)
        )

        rule_version.is_active = True
        await session.flush()
        await session.refresh(rule_version)

        return RuleVersionActivateResponse(
            version_id=rule_version.id,
            is_active=True,
            message="Rule version activated.",
        )

    async def get_active_rule_version(
        self,
        contract_code: str,
        session: AsyncSession,
    ) -> RuleVersionRead | None:
        """Return the currently active rule version for a contract, if any."""
        stmt = (
            select(RuleVersion)
            .where(
                RuleVersion.contract_code == contract_code,
                RuleVersion.is_active.is_(True),
            )
            .limit(1)
        )
        result = await session.execute(stmt)
        rv = result.scalar_one_or_none()
        if rv is None:
            return None
        return RuleVersionRead.model_validate(rv)

    async def _get_draft(
        self, extraction_id: str | uuid.UUID, session: AsyncSession
    ) -> ExtractionDraft:
        eid = (
            extraction_id
            if isinstance(extraction_id, uuid.UUID)
            else uuid.UUID(str(extraction_id))
        )
        draft = await session.get(ExtractionDraft, eid)
        if draft is None:
            raise ValueError(f"ExtractionDraft not found: {eid}")
        return draft