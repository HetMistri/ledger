import sqlalchemy as sa

from alembic import op

revision = "0001_initial_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "raw_documents",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("source_kind", sa.String(length=32), nullable=False),
        sa.Column("content_type", sa.String(length=64), nullable=False),
        sa.Column("size_bytes", sa.Integer(), nullable=False),
        sa.Column("storage_path", sa.String(length=64), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "source_kind IN ('treaty_file', 'edgar_reference', 'statement_json')",
            name="ck_raw_documents_source_kind",
        ),
        sa.CheckConstraint("size_bytes >= 0", name="ck_raw_documents_size_bytes"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("source_kind", "sha256", name="uq_raw_documents_kind_sha256"),
    )
    op.create_index("ix_raw_documents_sha256", "raw_documents", ["sha256"], unique=False)

    op.create_table(
        "statements",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("raw_document_id", sa.String(length=36), nullable=False),
        sa.Column("statement_ref", sa.String(length=128), nullable=False),
        sa.Column("contract_code", sa.String(length=128), nullable=False),
        sa.Column("period_start", sa.Date(), nullable=False),
        sa.Column("period_end", sa.Date(), nullable=False),
        sa.Column("currency", sa.String(length=3), nullable=False),
        sa.Column("cedant_ref", sa.String(length=128), nullable=False),
        sa.Column("lines_json", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("currency = 'INR'", name="ck_statements_currency_inr"),
        sa.CheckConstraint("period_end >= period_start", name="ck_statements_period_order"),
        sa.ForeignKeyConstraint(
            ["raw_document_id"], ["raw_documents.id"], ondelete="RESTRICT"
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "contract_code",
            "statement_ref",
            "period_start",
            "period_end",
            name="uq_statements_contract_ref_period",
        ),
    )
    op.create_index("ix_statements_raw_document_id", "statements", ["raw_document_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_statements_raw_document_id", table_name="statements")
    op.drop_table("statements")
    op.drop_index("ix_raw_documents_sha256", table_name="raw_documents")
    op.drop_table("raw_documents")
