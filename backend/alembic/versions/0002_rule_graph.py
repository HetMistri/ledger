"""Create rule graph tables.

Creates the extraction_drafts, rule_versions, clause_nodes and addendum_nodes
tables in foreign-key dependency order, matching app.rules.models exactly.

Downgrade drops the tables in reverse dependency order.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = "0002_rule_graph"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. extraction_drafts — no FK dependencies within this rule-graph set
    op.create_table(
        "extraction_drafts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("contract_code", sa.String(), nullable=False),
        sa.Column("draft_type", sa.String(), nullable=False),
        sa.Column("extraction_payload", sa.JSON(), nullable=False),
        sa.Column("source_document_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("approved_at", sa.DateTime(), nullable=True),
        sa.Column("rejected_at", sa.DateTime(), nullable=True),
        sa.Column("approved_by", sa.String(), nullable=True),
        sa.Column("rejection_reason", sa.String(), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.CheckConstraint(
            "status IN ('pending', 'approved', 'rejected')",
            name="chk_extraction_drafts_status",
        ),
    )
    op.create_index(
        op.f("ix_extraction_drafts_contract_code"),
        "extraction_drafts",
        ["contract_code"],
        unique=False,
    )

    # 2. rule_versions — FK to extraction_drafts.id
    op.create_table(
        "rule_versions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("contract_code", sa.String(), nullable=False),
        sa.Column("version_number", sa.Integer(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.Column(
            "source_extraction_draft_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("extraction_drafts.id"),
            nullable=False,
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(), server_default=sa.func.now(), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_rule_versions_contract_code"),
        "rule_versions",
        ["contract_code"],
        unique=False,
    )

    # 3. clause_nodes — FK to rule_versions.id
    op.create_table(
        "clause_nodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "rule_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("rule_versions.id"),
            nullable=False,
        ),
        sa.Column("clause_code", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_clause_nodes_rule_version_id"),
        "clause_nodes",
        ["rule_version_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_clause_nodes_clause_code"),
        "clause_nodes",
        ["clause_code"],
        unique=False,
    )

    # 4. addendum_nodes — FK to rule_versions.id
    op.create_table(
        "addendum_nodes",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "rule_version_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("rule_versions.id"),
            nullable=False,
        ),
        sa.Column("target_clause_code", sa.String(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("source_order", sa.Integer(), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("effective_from", sa.Date(), nullable=False),
        sa.Column("effective_to", sa.Date(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_addendum_nodes_rule_version_id"),
        "addendum_nodes",
        ["rule_version_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_addendum_nodes_target_clause_code"),
        "addendum_nodes",
        ["target_clause_code"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_table("addendum_nodes")
    op.drop_table("clause_nodes")
    op.drop_table("rule_versions")
    op.drop_table("extraction_drafts")
