"""Merge the rule graph and exceptions migration branches."""

revision = "0003_merge_heads"
down_revision = ("0002_rule_graph", "0002_exceptions_query_drafts")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
