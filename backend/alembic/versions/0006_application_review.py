"""Application evidence and hiring decisions.

Revision ID: 0006_application_review
Revises: 0005_contact_requests
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0006_application_review'
down_revision: Union[str, None] = '0005_contact_requests'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _application_id() -> sa.Column:
    return sa.Column('application_id', sa.String(), sa.ForeignKey('candidate_applications.id', ondelete='CASCADE'), nullable=False)


def upgrade() -> None:
    op.create_table(
        'application_evidence',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        _application_id(),
        sa.Column('criterion', sa.String(200), nullable=False),
        sa.Column('source', sa.String(20), nullable=False),
        sa.Column('supports', sa.Boolean(), nullable=False),
        sa.Column('excerpt', sa.Text(), nullable=False),
        sa.Column('author_id', sa.String(), nullable=False),
        sa.Column('author_name', sa.String(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'hiring_decisions',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        _application_id(),
        sa.Column('from_stage', sa.String(20), nullable=False),
        sa.Column('to_stage', sa.String(20), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('decided_by', sa.String(), nullable=False),
        sa.Column('decided_by_name', sa.String(), nullable=False),
        sa.Column('evidence_snapshot', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )
    for table in ('application_evidence', 'hiring_decisions'):
        for column in ('tenant_id', 'application_id'):
            op.create_index(f'ix_{table}_{column}', table, [column])
    op.create_index('ix_hiring_decisions_created_at', 'hiring_decisions', ['created_at'])


def downgrade() -> None:
    op.drop_table('hiring_decisions')
    op.drop_table('application_evidence')
