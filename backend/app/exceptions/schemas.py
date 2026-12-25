from __future__ import annotations

import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

ExceptionType = Literal[
    "commission_overcharge",
    "commission_underaccrual",
    "premium_mismatch",
    "loss_mismatch",
    "needs_review",
]
_NO_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")


def _clean_reference(value: str) -> str:
    if _NO_CONTROL_CHARS.search(value):
        raise ValueError("reference must not contain control characters")
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("reference must not be blank")
    return cleaned


class StrictExceptionModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Citation(StrictExceptionModel):
    clause_code: Annotated[str, Field(min_length=1, max_length=128)]
    addendum_ref: Annotated[str, Field(min_length=1, max_length=128)] | None = None
    source_document_id: Annotated[str, Field(min_length=1, max_length=128)] | None = None

    @model_validator(mode="after")
    def validate_references(self) -> Citation:
        self.clause_code = _clean_reference(self.clause_code)
        if self.addendum_ref is not None:
            self.addendum_ref = _clean_reference(self.addendum_ref)
        if self.source_document_id is not None:
            self.source_document_id = _clean_reference(self.source_document_id)
        return self


class ExceptionCreateRequest(StrictExceptionModel):
    reconciliation_id: Annotated[str, Field(min_length=1, max_length=36)]
    statement_id: Annotated[str, Field(min_length=1, max_length=36)]
    exception_type: ExceptionType
    stated_amount_paise: int
    computed_amount_paise: int
    difference_paise: int
    citation: Citation

    @model_validator(mode="after")
    def validate_difference(self) -> ExceptionCreateRequest:
        expected = self.stated_amount_paise - self.computed_amount_paise
        if self.difference_paise != expected:
            raise ValueError("difference_paise must equal stated_amount_paise - computed_amount_paise")
        return self


class QueryDraftCreateRequest(StrictExceptionModel):
    exception_id: Annotated[str, Field(min_length=1, max_length=36)]


class QueryDraftRead(StrictExceptionModel):
    id: str
    exception_id: str
    cedant_ref: str
    statement_ref: str
    contract_code: str
    wording: str
    status: Literal["draft"]
    created_at: datetime | None = None


class ExceptionRead(StrictExceptionModel):
    id: str
    reconciliation_id: str
    statement_id: str
    exception_type: ExceptionType
    stated_amount_paise: int
    computed_amount_paise: int
    difference_paise: int
    citation: Citation
    status: Literal["open", "resolved"]
    query_draft: QueryDraftRead
    created_at: datetime | None = None


def format_paise_inr(amount_paise: int) -> str:
    sign = "-" if amount_paise < 0 else ""
    rupees, remainder = divmod(abs(amount_paise), 100)
    return f"{sign}{rupees} INR {remainder:02d} paise"
