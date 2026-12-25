"""SQLAlchemy 2.x declarative models for the rule graph extraction system.

Defines the core TreatyLedger rule graph tables:

* ``extraction_drafts`` — provisional LLM/human extractions awaiting approval
* ``rule_versions`` — versioned rule sets per contract (ADR-002 version resolution)
* ``clause_nodes`` — individual clauses belonging to a rule version
* ``addendum_nodes`` — addenda targeting a clause code (ADR-002 addendum precedence)

All tech choices follow the approved stack: PostgreSQL + SQLAlchemy 2.x + Alembic.

Notes on the approved contract vs. PostgreSQL reality:
* All foreign-key columns are typed as ``UUID(as_uuid=True)`` to match the
  ``UUID`` primary keys they reference (``rule_version_id``,
  ``source_extraction_draft_id``). PostgreSQL does not implicitly cast text to
  uuid, so using ``String`` for FK columns would cause FK DDL to fail.
* ``source_document_id`` is typed as ``UUID(as_uuid=True)`` but deliberately has
  NO foreign key constraint: ``raw_documents`` (Phase 1) stores its primary key
  as ``String(36)``. The type mismatch would block FK DDL, so the FK should be
  added only after the column and the ``raw_documents.id`` type are aligned by
  an approved migration.
"""

import uuid
from datetime import date, datetime

from sqlalchemy import (
    JSON,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    func,
)
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class ExtractionDraft(Base):
    """A provisional extraction draft for a contract, awaiting approval/rejection."""

    __tablename__ = "extraction_drafts"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    contract_code: Mapped[str] = mapped_column(String, index=True, nullable=False)
    draft_type: Mapped[str] = mapped_column(String, nullable=False)
    extraction_payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    source_document_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), nullable=False,
        # raw_documents exists (Phase 1, Alembic revision 0001_initial_schema)
        # but its id is String(36), while this column is UUID(as_uuid=True).
        # The type mismatch would make an FK DDL fail, so no ForeignKey is
        # declared here; add one only after both sides are aligned by an
        # approved migration.
    )
    status: Mapped[str] = mapped_column(String, nullable=False, default="pending")
    approved_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    rejected_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    approved_by: Mapped[str | None] = mapped_column(String, nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    #: Rule versions sourced from this draft (one extraction draft -> many rule versions).
    rule_versions: Mapped[list["RuleVersion"]] = relationship(
        "RuleVersion", back_populates="source_extraction_draft"
    )

    __table_args__ = (
        CheckConstraint(
            status.in_(("pending", "approved", "rejected")),
            name="chk_extraction_drafts_status",
        ),
    )


class RuleVersion(Base):
    """A versioned rule set for a contract (ADR-002 version resolution)."""

    __tablename__ = "rule_versions"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    contract_code: Mapped[str] = mapped_column(String, index=True, nullable=False)
    version_number: Mapped[int] = mapped_column(Integer, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)
    source_extraction_draft_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("extraction_drafts.id"), nullable=False
    )
    is_active: Mapped[bool] = mapped_column(nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    #: Extraction draft that sourced this rule version (many rule versions -> one draft).
    source_extraction_draft: Mapped["ExtractionDraft"] = relationship(
        "ExtractionDraft", back_populates="rule_versions"
    )
    #: Clauses belonging to this rule version (one rule version -> many clauses).
    clauses: Mapped[list["ClauseNode"]] = relationship(
        "ClauseNode", back_populates="rule_version"
    )
    #: Addenda belonging to this rule version (one rule version -> many addenda).
    addenda: Mapped[list["AddendumNode"]] = relationship(
        "AddendumNode", back_populates="rule_version"
    )


class ClauseNode(Base):
    """An individual clause belonging to a rule version."""

    __tablename__ = "clause_nodes"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    rule_version_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("rule_versions.id"), index=True, nullable=False
    )
    clause_code: Mapped[str] = mapped_column(String, index=True, nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)

    #: Rule version this clause belongs to (many clauses -> one rule version).
    rule_version: Mapped["RuleVersion"] = relationship(
        "RuleVersion", back_populates="clauses"
    )


class AddendumNode(Base):
    """An addendum targeting a clause code (ADR-002 addendum precedence)."""

    __tablename__ = "addendum_nodes"

    id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )
    rule_version_id: Mapped[uuid.UUID] = mapped_column(
        PG_UUID(as_uuid=True), ForeignKey("rule_versions.id"), index=True, nullable=False
    )
    target_clause_code: Mapped[str] = mapped_column(
        String, index=True, nullable=False
    )
    version: Mapped[int] = mapped_column(Integer, nullable=False)
    source_order: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict] = mapped_column(JSON, nullable=False)
    effective_from: Mapped[date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[date | None] = mapped_column(Date, nullable=True)

    #: Rule version this addendum belongs to (many addenda -> one rule version).
    rule_version: Mapped["RuleVersion"] = relationship(
        "RuleVersion", back_populates="addenda"
    )
