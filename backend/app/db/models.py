from __future__ import annotations

from datetime import date, datetime
from uuid import uuid4

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base

SOURCE_KINDS = ("treaty_file", "edgar_reference", "statement_json")


def _new_id() -> str:
    return str(uuid4())


class RawDocument(Base):
    __tablename__ = "raw_documents"
    __table_args__ = (
        UniqueConstraint("source_kind", "sha256", name="uq_raw_documents_kind_sha256"),
        CheckConstraint(
            "source_kind IN ('treaty_file', 'edgar_reference', 'statement_json')",
            name="ck_raw_documents_source_kind",
        ),
        CheckConstraint("size_bytes >= 0", name="ck_raw_documents_size_bytes"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    sha256: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source_kind: Mapped[str] = mapped_column(String(32), nullable=False)
    content_type: Mapped[str] = mapped_column(String(64), nullable=False)
    size_bytes: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_path: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_json: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )


class Statement(Base):
    __tablename__ = "statements"
    __table_args__ = (
        UniqueConstraint(
            "contract_code",
            "statement_ref",
            "period_start",
            "period_end",
            name="uq_statements_contract_ref_period",
        ),
        CheckConstraint("currency = 'INR'", name="ck_statements_currency_inr"),
        CheckConstraint("period_end >= period_start", name="ck_statements_period_order"),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_new_id)
    raw_document_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("raw_documents.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    statement_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    contract_code: Mapped[str] = mapped_column(String(128), nullable=False)
    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False)
    cedant_ref: Mapped[str] = mapped_column(String(128), nullable=False)
    lines_json: Mapped[list] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
