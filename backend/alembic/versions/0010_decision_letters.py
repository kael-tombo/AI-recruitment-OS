"""A decision that its subject can read and answer.

Revision ID: 0010_decision_letters
Revises: 0009_waiting_until
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0010_decision_letters'
down_revision: Union[str, None] = '0009_waiting_until'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'decision_letters',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('decision_id', sa.String(), sa.ForeignKey('hiring_decisions.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('created_by', sa.String(), nullable=False),
        sa.Column('code_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('revoked_at', sa.DateTime(), nullable=True),
        sa.Column('first_opened_at', sa.DateTime(), nullable=True),
        sa.Column('answer', sa.Text(), nullable=True),
        sa.Column('answered_at', sa.DateTime(), nullable=True),
        sa.Column('reply', sa.Text(), nullable=True),
        sa.Column('replied_by_name', sa.String(), nullable=True),
        sa.Column('replied_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_decision_letters_tenant_id', 'decision_letters', ['tenant_id'])


def downgrade() -> None:
    op.drop_table('decision_letters')
