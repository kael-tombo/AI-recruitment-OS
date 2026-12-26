"""The public name of a skill, with the rule that found it.

Revision ID: 0011_skill_names
Revises: 0010_decision_letters
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0011_skill_names'
down_revision: Union[str, None] = '0010_decision_letters'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column('resume_claims', sa.Column('skill_match', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('resume_claims', 'skill_match')
