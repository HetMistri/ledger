from __future__ import annotations

from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.exceptions.schemas import (
    Citation,
    ExceptionCreateRequest,
    ExceptionRead,
    QueryDraftCreateRequest,
    QueryDraftRead,
)
from app.ingestion.schemas import IsoDate, StatementLine

ApiExceptionType = Literal[
    "commission_overcharge",
    "commission_underaccrual",
    "premium_mismatch",
    "loss_mismatch",
    "needs_review",
]


class StrictApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class RawDocumentRead(StrictApiModel):
    id: str
    sha256: str
    source_kind: str
    content_type: str
    size_bytes: int
    metadata: dict[str, Any]
    created_at: datetime | None = None


class StatementRead(StrictApiModel):
    id: str
    raw_document_id: str
    statement_ref: str
    contract_code: str
    period_start: date
    period_end: date
    currency: Literal["INR"]
    cedant_ref: str
    lines: list[StatementLine]
    created_at: datetime | None = None


class ExtractionCreateRequest(StrictApiModel):
    raw_document_id: Annotated[str, Field(min_length=1, max_length=36)]
    payload: dict[str, Any]


class ExtractionFromDocumentRequest(StrictApiModel):
    raw_document_id: Annotated[str, Field(min_length=1, max_length=36)]
    contract_code: Annotated[str, Field(min_length=1)]
    draft_type: Literal["clause", "addendum", "statement"]
    document_text: Annotated[str, Field(min_length=1)]


class ExtractionDecisionRequest(StrictApiModel):
    decision: Literal["approve", "reject"]


class ExtractionDraftRead(StrictApiModel):
    id: str
    raw_document_id: str
    status: Literal["pending", "approved", "rejected"]
    payload: dict[str, Any]
    rule_version_id: str | None = None
    created_at: datetime | None = None


class RuleVersionRead(StrictApiModel):
    id: str
    contract_code: str
    version_number: int
    status: Literal["inactive", "active"]
    activated_at: datetime | None = None


class ReconcileRequest(StrictApiModel):
    statement_id: Annotated[str, Field(min_length=1, max_length=36)]
    resolution_date: IsoDate


class ReconciliationResultRead(StrictApiModel):
    id: str
    statement_id: str
    status: str
    computed_amounts: dict[str, int]
    stated_amounts: dict[str, int]
    discrepancies: list[dict[str, Any]]
    citations: list[Citation]
    warnings: list[str] = []
    created_at: datetime | None = None


__all__ = [
    "ApiExceptionType",
    "Citation",
    "ExceptionCreateRequest",
    "ExceptionRead",
    "ExtractionCreateRequest",
    "ExtractionDecisionRequest",
    "ExtractionDraftRead",
    "ExtractionFromDocumentRequest",
    "QueryDraftCreateRequest",
    "QueryDraftRead",
    "RawDocumentRead",
    "ReconcileRequest",
    "ReconciliationResultRead",
    "RuleVersionRead",
    "StatementLine",
    "StatementRead",
]
