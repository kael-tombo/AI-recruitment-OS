"""Public contact requests.

Revision ID: 0005_contact_requests
Revises: 0004_assessment_sessions
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0005_contact_requests'
down_revision: Union[str, None] = '0004_assessment_sessions'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'contact_requests',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('name', sa.String(120), nullable=False),
        sa.Column('email', sa.String(254), nullable=False),
        sa.Column('organization', sa.String(160), nullable=True),
        sa.Column('intent', sa.String(40), nullable=False),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_contact_requests_email', 'contact_requests', ['email'])
    op.create_index('ix_contact_requests_created_at', 'contact_requests', ['created_at'])


def downgrade() -> None:
    op.drop_table('contact_requests')
