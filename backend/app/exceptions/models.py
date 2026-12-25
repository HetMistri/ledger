from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    JSON,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.models import _new_id

EXCEPTION_TYPES = (
    "commission_overcharge",
    "commission_underaccrual",
    "premium_mismatch",
    "loss_mismatch",
    "needs_review",
)


class ExceptionRecord(Base):
    __tablename__ = "exceptions"
    __table_args__ = (
        CheckConstraint(
            "exception_type IN ('commission_overcharge', 'commission_underaccrual', "
            "'premium_mismatch', 'loss_mismatch', 'needs_review')",
            name="ck_exceptions_type",
        ),
        CheckConstraint("status IN ('open', 'resolved')", name="ck_exceptions_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    reconciliation_id: Mapped[str] = mapped_column(String(36), nullable=False, index=True)
    statement_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("statements.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    exception_type: Mapped[str] = mapped_column(String(32), nullable=False)
    stated_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    computed_amount_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    difference_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    citation_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class QueryDraft(Base):
    __tablename__ = "query_drafts"
    __table_args__ = (
        UniqueConstraint("exception_id", name="uq_query_drafts_exception"),
        CheckConstraint("status = 'draft'", name="ck_query_drafts_status"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    exception_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("exceptions.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    cedant_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    statement_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    contract_code: Mapped[str] = mapped_column(String(128), nullable=False)
    wording: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="draft")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


__all__ = ["EXCEPTION_TYPES", "ExceptionRecord", "QueryDraft"]
