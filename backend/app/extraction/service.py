"""Service layer for the TreatyLedger extraction workflow.

LLM output is treated as a suggestion, never an authoritative business
decision. This service validates structured extraction output against the
appropriate Pydantic schema before persisting it as a reviewable draft.
Invalid output raises ``ValueError`` and is never silently accepted.
"""

from __future__ import annotations

import uuid
from typing import Literal

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.extraction.schemas import (
    AddendumExtractionOutput,
    ClauseExtractionOutput,
    StatementExtractionOutput,
)
from app.rules.models import ExtractionDraft
from app.rules.schemas import ExtractionDraftRead

_DRAFT_TYPE_TO_SCHEMA: dict[str, type] = {
    "clause": ClauseExtractionOutput,
    "addendum": AddendumExtractionOutput,
    "statement": StatementExtractionOutput,
}


class ExtractionService:
    """Service implementing the extraction draft workflow."""

    async def create_extraction_draft(
        self,
        contract_code: str,
        draft_type: Literal["clause", "addendum", "statement"],
        extraction_output: dict,
        source_document_id: str | uuid.UUID,
        session: AsyncSession,
    ) -> ExtractionDraftRead:
        """Validate LLM output and create a pending extraction draft."""
        schema_cls = _DRAFT_TYPE_TO_SCHEMA.get(draft_type)
        if schema_cls is None:
            raise ValueError(f"Unknown draft_type: {draft_type!r}")

        try:
            # pydantic v2 model_validate; type:narrowed at call site
            validated = schema_cls.model_validate(extraction_output)  # type: ignore[attr-defined]
        except Exception as exc:
            raise ValueError(
                f"Extraction output failed validation for {draft_type}: {exc}"
            ) from exc

        src_id = (
            source_document_id
            if isinstance(source_document_id, uuid.UUID)
            else uuid.UUID(str(source_document_id))
        )

        draft = ExtractionDraft(
            contract_code=contract_code,
            draft_type=draft_type,
            extraction_payload=validated.model_dump(mode="json"),
            source_document_id=src_id,
            status="pending",
        )
        session.add(draft)
        await session.flush()
        await session.refresh(draft)
        return ExtractionDraftRead.model_validate(draft)

    async def get_extraction_draft(
        self,
        extraction_id: str | uuid.UUID,
        session: AsyncSession,
    ) -> ExtractionDraftRead | None:
        """Fetch a single extraction draft by id."""
        eid = (
            extraction_id
            if isinstance(extraction_id, uuid.UUID)
            else uuid.UUID(str(extraction_id))
        )
        draft = await session.get(ExtractionDraft, eid)
        if draft is None:
            return None
        return ExtractionDraftRead.model_validate(draft)

    async def list_extraction_drafts(
        self,
        contract_code: str,
        status: str | None = None,
        session: AsyncSession | None = None,
    ) -> list[ExtractionDraftRead]:
        """List extraction drafts for a contract, optionally filtered by status."""
        if session is None:
            raise ValueError("An async session is required.")

        stmt = select(ExtractionDraft).where(
            ExtractionDraft.contract_code == contract_code
        )
        if status is not None:
            stmt = stmt.where(ExtractionDraft.status == status)
        result = await session.execute(stmt)
        drafts = result.scalars().all()
        return [ExtractionDraftRead.model_validate(d) for d in drafts]