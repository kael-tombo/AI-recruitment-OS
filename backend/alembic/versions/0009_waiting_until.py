"""When the AI platform will try a postponed run again.

Revision ID: 0009_waiting_until
Revises: 0008_guides_and_shares
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0009_waiting_until'
down_revision: Union[str, None] = '0008_guides_and_shares'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ('interview_guides', 'resume_extractions')


def upgrade() -> None:
    for table in TABLES:
        op.add_column(table, sa.Column('waiting_until', sa.DateTime(), nullable=True))


def downgrade() -> None:
    for table in TABLES:
        op.drop_column(table, 'waiting_until')
