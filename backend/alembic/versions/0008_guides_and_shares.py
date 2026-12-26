"""Interview guides, and claims that a person shares.

Revision ID: 0008_guides_and_shares
Revises: 0007_tenants_and_support
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0008_guides_and_shares'
down_revision: Union[str, None] = '0007_tenants_and_support'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'interview_guides',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('job_id', sa.String(), sa.ForeignKey('jobs.id', ondelete='CASCADE'), nullable=False),
        sa.Column('origin', sa.String(10), nullable=False),
        sa.Column('language', sa.String(2), nullable=False),
        sa.Column('criteria', sa.JSON(), nullable=False),
        sa.Column('questions', sa.JSON(), nullable=False),
        sa.Column('requested_by', sa.String(), nullable=False),
        sa.Column('requested_by_name', sa.String(), nullable=False),
        sa.Column('edited_by_name', sa.String(), nullable=True),
        sa.Column('status', sa.String(), nullable=False),
        sa.Column('workflow_id', sa.String(), nullable=True),
        sa.Column('workflow_version', sa.Integer(), nullable=True),
        sa.Column('brain_run_id', sa.String(), nullable=True),
        sa.Column('error', sa.String(), nullable=True),
        sa.Column('input_tokens', sa.Integer(), nullable=True),
        sa.Column('output_tokens', sa.Integer(), nullable=True),
        sa.Column('cost_usd', sa.Float(), nullable=True),
        sa.Column('last_checked_at', sa.DateTime(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('finished_at', sa.DateTime(), nullable=True),
        sa.Column('version', sa.Integer(), nullable=True),
        sa.Column('approved_by', sa.String(), nullable=True),
        sa.Column('approved_by_name', sa.String(), nullable=True),
        sa.Column('approved_at', sa.DateTime(), nullable=True),
        sa.Column('retired_at', sa.DateTime(), nullable=True),
    )
    for column in ('tenant_id', 'job_id', 'status'):
        op.create_index(f'ix_interview_guides_{column}', 'interview_guides', [column])
    op.create_index('ix_interview_guides_brain_run_id', 'interview_guides', ['brain_run_id'], unique=True)

    op.create_table(
        'claim_shares',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('owner_user_id', sa.String(), nullable=False),
        sa.Column('recipient', sa.String(200), nullable=False),
        sa.Column('code_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('show_quotes', sa.Boolean(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('revoked_at', sa.DateTime(), nullable=True),
    )
    for column in ('tenant_id', 'owner_user_id'):
        op.create_index(f'ix_claim_shares_{column}', 'claim_shares', [column])
    op.create_table(
        'claim_share_items',
        sa.Column('share_id', sa.String(), sa.ForeignKey('claim_shares.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('claim_id', sa.String(), sa.ForeignKey('resume_claims.id', ondelete='CASCADE'), primary_key=True),
    )
    op.create_index('ix_claim_share_items_claim_id', 'claim_share_items', ['claim_id'])
    op.create_table(
        'claim_share_views',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('share_id', sa.String(), sa.ForeignKey('claim_shares.id', ondelete='CASCADE'), nullable=False),
        sa.Column('viewer_tenant_id', sa.String(), nullable=False),
        sa.Column('viewer_user_id', sa.String(), nullable=False),
        sa.Column('viewer_name', sa.String(), nullable=False),
        sa.Column('workspace_name', sa.String(), nullable=True),
        sa.Column('viewed_at', sa.DateTime(), nullable=False),
    )
    op.create_index('ix_claim_share_views_share_id', 'claim_share_views', ['share_id'])


def downgrade() -> None:
    for table in ('claim_share_views', 'claim_share_items', 'claim_shares', 'interview_guides'):
        op.drop_table(table)
