from __future__ import annotations

import re
from datetime import date, datetime
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

LineType = Literal["premium", "loss", "commission"]
Currency = Literal["INR"]
_ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def _parse_iso_date(value: Any) -> date:
    if isinstance(value, date) and not isinstance(value, datetime):
        return value
    if isinstance(value, str) and _ISO_DATE_RE.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError as exc:
            raise ValueError("date must be a valid YYYY-MM-DD calendar date") from exc
    raise ValueError("date must be a YYYY-MM-DD string or date object")


IsoDate = Annotated[date, BeforeValidator(_parse_iso_date)]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class StatementLine(StrictModel):
    line_type: LineType
    amount_paise: int
    rate_bps: int | None
    description: str | None


class StatementDocument(StrictModel):
    statement_ref: str = Field(min_length=1, max_length=128)
    contract_code: str = Field(min_length=1, max_length=128)
    period_start: IsoDate
    period_end: IsoDate
    currency: Currency
    cedant_ref: str = Field(min_length=1, max_length=128)
    lines: list[StatementLine]

    @model_validator(mode="after")
    def validate_period(self) -> StatementDocument:
        if self.period_end < self.period_start:
            raise ValueError("period_end must be on or after period_start")
        return self


class EdgarReference(StrictModel):
    accession_number: str = Field(min_length=1, max_length=64)
    cik: str | None = None
    filing_type: str | None = None
    filing_date: IsoDate | None = None
    description: str | None = None
