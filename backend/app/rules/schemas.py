"""Pydantic schemas for TreatyLedger rule graph models.

Schemas for extraction drafts, rule versions, clause nodes, addendum nodes,
and the approval/activation request/response contracts used by the rules API.

Conventions:
- Monetary values are integer paise (ADR-004); no floats in financial paths.
- Optional fields use ``X | None`` (Python 3.10+ idiom; equivalent to
  ``Optional[X]``).
- Read schemas enable ORM mode via ``model_config = ConfigDict(from_attributes=True)``.
- Status values are constrained to ``pending``/``approved``/``rejected``.
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ExtractionDraftBase(BaseModel):
    """Shared fields for extraction draft create/read schemas."""

    contract_code: str = Field(..., description="Contract or treaty code.")
    draft_type: Literal["clause", "addendum", "statement"] = Field(
        ..., description="Type of extraction draft."
    )
    extraction_payload: dict = Field(..., description="Validated extraction payload.")
    source_document_id: UUID = Field(..., description="Source document identifier.")


class ExtractionDraftCreate(ExtractionDraftBase):
    """Payload for creating an extraction draft from validated extraction output."""


class ExtractionDraftUpdate(BaseModel):
    """Payload for approving or rejecting an extraction draft.

    ``approved_at`` and ``rejected_at`` are set server-side and are not
    accepted from the client.
    """

    status: Literal["pending", "approved", "rejected"] = Field(
        ..., description="New draft status."
    )
    approved_by: str | None = Field(
        None, description="Actor who approved the draft, if any."
    )
    rejection_reason: str | None = Field(
        None, description="Reason for rejection, if rejected."
    )


class ExtractionDraftRead(ExtractionDraftBase):
    """Extraction draft returned from the API, including server-managed metadata."""

    id: UUID = Field(..., description="Extraction draft identifier.")
    status: str = Field(..., description="Draft lifecycle status.")
    approved_at: datetime | None = Field(
        None, description="Timestamp when the draft was approved, if any."
    )
    rejected_at: datetime | None = Field(
        None, description="Timestamp when the draft was rejected, if any."
    )
    approved_by: str | None = Field(
        None, description="Actor who approved the draft, if any."
    )
    rejection_reason: str | None = Field(
        None, description="Reason for rejection, if rejected."
    )
    created_at: datetime = Field(..., description="Creation timestamp.")
    updated_at: datetime = Field(..., description="Last update timestamp.")

    model_config = ConfigDict(from_attributes=True)


class RuleVersionBase(BaseModel):
    """Shared fields for rule version create/read schemas."""

    contract_code: str = Field(..., description="Contract or treaty code.")
    version_number: int = Field(..., description="Rule version number.")
    effective_from: date = Field(..., description="Rule version effective start date.")
    effective_to: date | None = Field(
        None, description="Rule version effective end date, if any."
    )
    source_extraction_draft_id: UUID = Field(
        ..., description="Extraction draft that sourced this rule version."
    )
    is_active: bool = Field(
        False, description="Whether this rule version is currently active."
    )


class RuleVersionCreate(RuleVersionBase):
    """Payload for creating a rule version from an approved extraction draft."""


class RuleVersionRead(RuleVersionBase):
    """Rule version returned from the API, including server-managed metadata."""

    id: UUID = Field(..., description="Rule version identifier.")
    created_at: datetime = Field(..., description="Creation timestamp.")

    model_config = ConfigDict(from_attributes=True)


class RuleVersionActivateRequest(BaseModel):
    """Request to explicitly activate a rule version."""

    version_id: UUID = Field(
        ..., description="Identifier of the rule version to activate."
    )


class RuleVersionActivateResponse(BaseModel):
    """Response confirming the activation of a rule version."""

    version_id: UUID = Field(
        ..., description="Identifier of the activated rule version."
    )
    is_active: bool = Field(..., description="Whether the rule version is active.")
    message: str = Field(..., description="Human-readable activation result message.")


class ClauseNodeRead(BaseModel):
    """A clause node returned from the API."""

    id: UUID = Field(..., description="Clause node identifier.")
    rule_version_id: UUID = Field(
        ..., description="Identifier of the rule version this clause belongs to."
    )
    clause_code: str = Field(..., description="Treaty clause code.")
    version: int = Field(..., description="Clause version number.")
    content: dict = Field(..., description="Clause content fields.")
    effective_from: date = Field(..., description="Clause effective start date.")
    effective_to: date | None = Field(
        None, description="Clause effective end date, if any."
    )

    model_config = ConfigDict(from_attributes=True)


class AddendumNodeRead(BaseModel):
    """An addendum node returned from the API."""

    id: UUID = Field(..., description="Addendum node identifier.")
    rule_version_id: UUID = Field(
        ..., description="Identifier of the rule version this addendum belongs to."
    )
    target_clause_code: str = Field(
        ..., description="Clause code the addendum targets."
    )
    version: int = Field(..., description="Addendum version number.")
    source_order: int = Field(..., description="Ordering key for addendum precedence.")
    content: dict = Field(..., description="Addendum override fields.")
    effective_from: date = Field(..., description="Addendum effective start date.")
    effective_to: date | None = Field(
        None, description="Addendum effective end date, if any."
    )

    model_config = ConfigDict(from_attributes=True)


class ApprovalTransitionResponse(BaseModel):
    """Response describing an extraction draft status transition."""

    extraction_id: UUID = Field(..., description="Identifier of the extraction draft.")
    previous_status: str = Field(..., description="Status before the transition.")
    new_status: str = Field(..., description="Status after the transition.")
    message: str = Field(..., description="Human-readable transition result message.")
