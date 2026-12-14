"""Durable assessment sessions.

Revision ID: 0004_assessment_sessions
Revises: 0003_resume_intelligence
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0004_assessment_sessions'
down_revision: Union[str, None] = '0003_resume_intelligence'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'assessment_sessions',
        sa.Column('id', sa.String(), nullable=False),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('user_id', sa.String(), nullable=False),
        sa.Column('problem_id', sa.String(), nullable=False),
        sa.Column('language', sa.String(), nullable=False),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('hints_used', sa.Integer(), nullable=False),
        sa.Column('code_submissions', sa.Integer(), nullable=False),
        sa.Column('tests_passed', sa.Integer(), nullable=True),
        sa.Column('tests_total', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(
        op.f('ix_assessment_sessions_tenant_id'),
        'assessment_sessions',
        ['tenant_id'],
        unique=False,
    )
    op.create_index(
        op.f('ix_assessment_sessions_user_id'),
        'assessment_sessions',
        ['user_id'],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(op.f('ix_assessment_sessions_user_id'), table_name='assessment_sessions')
    op.drop_index(op.f('ix_assessment_sessions_tenant_id'), table_name='assessment_sessions')
    op.drop_table('assessment_sessions')
