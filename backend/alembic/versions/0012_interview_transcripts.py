"""A transcript that the candidate agreed to, and evidence that quotes it.

Revision ID: 0012_interview_transcripts
Revises: 0011_skill_names
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0012_interview_transcripts'
down_revision: Union[str, None] = '0011_skill_names'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        'interview_transcripts',
        sa.Column('id', sa.String(), primary_key=True),
        sa.Column('tenant_id', sa.String(), nullable=False),
        sa.Column('interview_id', sa.String(), sa.ForeignKey('interviews.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('created_by', sa.String(), nullable=False),
        sa.Column('code_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('terms_version', sa.Integer(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=False),
        sa.Column('agreed', sa.Boolean(), nullable=True),
        sa.Column('answered_at', sa.DateTime(), nullable=True),
        sa.Column('withdrawn_at', sa.DateTime(), nullable=True),
        sa.Column('text', sa.Text(), nullable=True),
        sa.Column('text_added_by_name', sa.String(), nullable=True),
        sa.Column('text_added_at', sa.DateTime(), nullable=True),
    )
    op.create_index('ix_interview_transcripts_tenant_id', 'interview_transcripts', ['tenant_id'])
    op.add_column('application_evidence', sa.Column('quote', sa.Text(), nullable=True))
    op.add_column('application_evidence', sa.Column('transcript_id', sa.String(), nullable=True))
    op.create_index('ix_application_evidence_transcript_id', 'application_evidence', ['transcript_id'])


def downgrade() -> None:
    op.drop_index('ix_application_evidence_transcript_id', table_name='application_evidence')
    op.drop_column('application_evidence', 'transcript_id')
    op.drop_column('application_evidence', 'quote')
    op.drop_table('interview_transcripts')
