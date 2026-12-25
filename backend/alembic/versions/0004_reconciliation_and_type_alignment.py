"""Reconciliation results, audit columns, document FK and 64-bit money columns."""

import sqlalchemy as sa

from alembic import op

revision = "0004_reconciliation_results"
down_revision = "0003_merge_heads"
branch_labels = None
depends_on = None

_PAISE_COLUMNS = ("stated_amount_paise", "computed_amount_paise", "difference_paise")


def upgrade() -> None:
    with op.batch_alter_table("extraction_drafts") as batch:
        batch.alter_column(
            "source_document_id",
            existing_type=sa.Uuid(),
            type_=sa.String(length=36),
            existing_nullable=False,
            postgresql_using="source_document_id::text",
        )
        batch.create_foreign_key(
            "fk_extraction_drafts_source_document",
            "raw_documents",
            ["source_document_id"],
            ["id"],
            ondelete="RESTRICT",
        )
    op.add_column("rule_versions", sa.Column("activated_at", sa.DateTime(), nullable=True))
    op.add_column("rule_versions", sa.Column("activated_by", sa.String(), nullable=True))
    # No rows can exist yet: the API never persisted addendum nodes before this.
    with op.batch_alter_table("addendum_nodes") as batch:
        batch.add_column(sa.Column("addendum_code", sa.String(), nullable=False))
    # int32 overflows above about INR 2.1 crore expressed in paise.
    with op.batch_alter_table("exceptions") as batch:
        for column in _PAISE_COLUMNS:
            batch.alter_column(
                column, existing_type=sa.Integer(), type_=sa.BigInteger(), existing_nullable=False
            )
    op.create_table(
        "reconciliation_results",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("statement_id", sa.String(length=36), nullable=False),
        sa.Column("resolution_date", sa.Date(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("computed_amounts", sa.JSON(), nullable=False),
        sa.Column("stated_amounts", sa.JSON(), nullable=False),
        sa.Column("discrepancies", sa.JSON(), nullable=False),
        sa.Column("citations", sa.JSON(), nullable=False),
        sa.Column("warnings", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["statement_id"], ["statements.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_reconciliation_results_statement_id", "reconciliation_results", ["statement_id"]
    )


def downgrade() -> None:
    op.drop_table("reconciliation_results")
    with op.batch_alter_table("exceptions") as batch:
        for column in _PAISE_COLUMNS:
            batch.alter_column(
                column, existing_type=sa.BigInteger(), type_=sa.Integer(), existing_nullable=False
            )
    with op.batch_alter_table("addendum_nodes") as batch:
        batch.drop_column("addendum_code")
    op.drop_column("rule_versions", "activated_by")
    op.drop_column("rule_versions", "activated_at")
    with op.batch_alter_table("extraction_drafts") as batch:
        batch.drop_constraint("fk_extraction_drafts_source_document", type_="foreignkey")
        batch.alter_column(
            "source_document_id",
            existing_type=sa.String(length=36),
            type_=sa.Uuid(),
            existing_nullable=False,
            postgresql_using="source_document_id::uuid",
        )
