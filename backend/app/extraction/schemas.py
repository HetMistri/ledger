"""Pydantic output schemas for TreatyLedger document extraction.

Structured LLM extraction results for reinsurance treaty clauses,
addenda, and cedant statements, plus the extraction draft creation
payload used to persist drafts for human review.

Conventions:
- Monetary values are integer paise (ADR-004); no floats in financial paths.
- Ratios and rates use integer basis points (bps) to avoid floating point.
- Optional fields use ``X | None`` (Python 3.10+ idiom; equivalent to
  ``Optional[X]``).
- Mutable defaults use ``Field(default_factory=...)`` to avoid the mutable
  default argument antipattern.
"""

from __future__ import annotations

from datetime import date
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, Field

# Range of the INTEGER columns these values are stored in.
DbInt = Annotated[int, Field(ge=-(2**31), le=2**31 - 1)]


def _check_additive_fields(content: dict) -> dict:
    if not isinstance(content.get("additive_fields", {}), dict):
        raise ValueError("additive_fields must be an object")  # noqa: TRY004 - pydantic
    return content


RuleContent = Annotated[dict, AfterValidator(_check_additive_fields)]


class ClauseExtractionOutput(BaseModel):
    """Structured extraction of a single treaty clause from a document."""

    clause_code: str = Field(..., description="Treaty clause code (e.g. 'CL-01').")
    version: DbInt = Field(..., description="Clause version number.")
    effective_from: date = Field(..., description="Clause effective start date.")
    effective_to: date | None = Field(
        None, description="Clause effective end date, if any."
    )
    content: RuleContent = Field(..., description="Extracted clause content fields.")
    source_text: str = Field(..., description="Verbatim source text from the document.")
    page_refs: list[str] = Field(
        default_factory=list,
        description="Page references for the source text.",
    )


class AddendumExtractionOutput(BaseModel):
    """Structured extraction of a treaty addendum targeting a clause."""

    addendum_code: str | None = Field(
        None, description="Addendum reference used in citations, if the document has one."
    )
    target_clause_code: str = Field(
        ..., description="Clause code the addendum targets."
    )
    version: DbInt = Field(..., description="Addendum version number.")
    effective_from: date = Field(..., description="Addendum effective start date.")
    effective_to: date | None = Field(
        None, description="Addendum effective end date, if any."
    )
    source_order: DbInt = Field(..., description="Ordering key for addendum precedence.")
    content: RuleContent = Field(..., description="Addendum override fields.")
    source_text: str = Field(..., description="Verbatim source text from the document.")
    page_refs: list[str] = Field(
        default_factory=list,
        description="Page references for the source text.",
    )


class StatementExtractionOutput(BaseModel):
    """Structured extraction of a cedant statement.

    Monetary values use integer paise (ADR-004). Ratios and rates use
    integer basis points so no floating-point arithmetic appears in the
    financial path.
    """

    statement_reference: str = Field(..., description="Unique statement reference.")
    premium_paise: int = Field(..., description="Premium in integer paise (no float).")
    loss_ratio_bps: int | None = Field(
        None, description="Loss ratio in basis points (integer)."
    )
    commission_rate_bps: int | None = Field(
        None, description="Commission rate in basis points (integer)."
    )
    currency: str = Field("INR", description="Statement currency (ISO code).")
    line_items: list[dict] = Field(
        default_factory=list,
        description="Statement line items.",
    )


class ExtractionDraftCreate(BaseModel):
    """Payload for creating an extraction draft from validated LLM output."""

    contract_code: str = Field(..., description="Contract or treaty code.")
    draft_type: Literal["clause", "addendum", "statement"] = Field(
        ..., description="Type of extraction draft."
    )
    extraction_output: dict = Field(..., description="Validated LLM extraction output.")
    source_document_id: str = Field(..., description="Source document identifier.")
