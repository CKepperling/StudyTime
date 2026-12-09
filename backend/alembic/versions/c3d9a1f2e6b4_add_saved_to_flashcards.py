"""add saved to flashcards (US-002, ADR-0002)

Revision ID: c3d9a1f2e6b4
Revises: bb2950df8057
Create Date: 2026-12-09 16:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'c3d9a1f2e6b4'
down_revision: Union[str, None] = 'bb2950df8057'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # server_default backfills existing cards as "not saved". It stays
    # in place (unlike bb2950df8057) because false is the right default
    # for every new card too.
    op.add_column(
        'flashcards',
        sa.Column('saved', sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade() -> None:
    op.drop_column('flashcards', 'saved')
