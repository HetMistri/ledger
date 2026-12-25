import sqlalchemy as sa

from alembic import op

revision = "0002_exceptions_query_drafts"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "exceptions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("reconciliation_id", sa.String(length=36), nullable=False),
        sa.Column("statement_id", sa.String(length=36), nullable=False),
        sa.Column("exception_type", sa.String(length=32), nullable=False),
        sa.Column("stated_amount_paise", sa.Integer(), nullable=False),
        sa.Column("computed_amount_paise", sa.Integer(), nullable=False),
        sa.Column("difference_paise", sa.Integer(), nullable=False),
        sa.Column("citation_json", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "exception_type IN ('commission_overcharge', 'commission_underaccrual', "
            "'premium_mismatch', 'loss_mismatch', 'needs_review')",
            name="ck_exceptions_type",
        ),
        sa.CheckConstraint("status IN ('open', 'resolved')", name="ck_exceptions_status"),
        sa.ForeignKeyConstraint(["statement_id"], ["statements.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_exceptions_reconciliation_id", "exceptions", ["reconciliation_id"], unique=False)
    op.create_index("ix_exceptions_statement_id", "exceptions", ["statement_id"], unique=False)

    op.create_table(
        "query_drafts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("exception_id", sa.String(length=36), nullable=False),
        sa.Column("cedant_ref", sa.String(length=128), nullable=False),
        sa.Column("statement_ref", sa.String(length=128), nullable=False),
        sa.Column("contract_code", sa.String(length=128), nullable=False),
        sa.Column("wording", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status = 'draft'", name="ck_query_drafts_status"),
        sa.ForeignKeyConstraint(["exception_id"], ["exceptions.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("exception_id", name="uq_query_drafts_exception"),
    )
    op.create_index("ix_query_drafts_exception_id", "query_drafts", ["exception_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_query_drafts_exception_id", table_name="query_drafts")
    op.drop_table("query_drafts")
    op.drop_index("ix_exceptions_statement_id", table_name="exceptions")
    op.drop_index("ix_exceptions_reconciliation_id", table_name="exceptions")
    op.drop_table("exceptions")
