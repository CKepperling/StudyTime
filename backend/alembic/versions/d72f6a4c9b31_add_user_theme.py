"""Add account theme preference (US-002).

Coordinate the down_revision with other feature migrations before merging.
"""
from alembic import op
import sqlalchemy as sa

revision = "d72f6a4c9b31"
down_revision = "bb2950df8057"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column(
        "users", sa.Column("theme", sa.String(10), nullable=False, server_default="system")
    )


def downgrade():
    op.drop_column("users", "theme")
