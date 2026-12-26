"""Resume intelligence and Brain Gateway tables.

Revision ID: 0003_resume_intelligence
Revises: feb705aec2e9
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = '0003_resume_intelligence'
down_revision: Union[str, None] = 'feb705aec2e9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table('brain_erasure_obligations',
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('brain_run_id', sa.String(), nullable=False),
    sa.Column('requested_at', sa.DateTime(), nullable=False),
    sa.Column('fulfilled_at', sa.DateTime(), nullable=True),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('brain_run_id')
    )
    op.create_index(op.f('ix_brain_erasure_obligations_tenant_id'), 'brain_erasure_obligations', ['tenant_id'], unique=False)
    op.create_table('brain_webhook_receipts',
    sa.Column('event_id', sa.String(), nullable=False),
    sa.Column('run_id', sa.String(), nullable=False),
    sa.Column('event_type', sa.String(), nullable=False),
    sa.Column('received_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('event_id')
    )
    op.create_index(op.f('ix_brain_webhook_receipts_run_id'), 'brain_webhook_receipts', ['run_id'], unique=False)
    op.create_table('resume_documents',
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('owner_user_id', sa.String(), nullable=False),
    sa.Column('file_name', sa.String(), nullable=False),
    sa.Column('content_type', sa.String(), nullable=False),
    sa.Column('size_bytes', sa.Integer(), nullable=False),
    sa.Column('sha256', sa.String(), nullable=False),
    sa.Column('content', sa.LargeBinary(), nullable=False),
    sa.Column('text', sa.Text(), nullable=False),
    sa.Column('text_status', sa.String(), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id'),
    sa.UniqueConstraint('tenant_id', 'owner_user_id', 'sha256', name='uq_resume_owner_content')
    )
    op.create_index(op.f('ix_resume_documents_owner_user_id'), 'resume_documents', ['owner_user_id'], unique=False)
    op.create_index(op.f('ix_resume_documents_tenant_id'), 'resume_documents', ['tenant_id'], unique=False)
    op.create_table('resume_extractions',
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('document_id', sa.String(), nullable=False),
    sa.Column('requested_by', sa.String(), nullable=False),
    sa.Column('consented_at', sa.DateTime(), nullable=False),
    sa.Column('status', sa.String(), nullable=False),
    sa.Column('workflow_id', sa.String(), nullable=False),
    sa.Column('workflow_version', sa.Integer(), nullable=False),
    sa.Column('brain_run_id', sa.String(), nullable=True),
    sa.Column('error', sa.String(), nullable=True),
    sa.Column('input_tokens', sa.Integer(), nullable=True),
    sa.Column('output_tokens', sa.Integer(), nullable=True),
    sa.Column('cost_usd', sa.Float(), nullable=True),
    sa.Column('last_checked_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('finished_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['document_id'], ['resume_documents.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_extractions_brain_run_id'), 'resume_extractions', ['brain_run_id'], unique=True)
    op.create_index(op.f('ix_resume_extractions_document_id'), 'resume_extractions', ['document_id'], unique=False)
    op.create_index(op.f('ix_resume_extractions_status'), 'resume_extractions', ['status'], unique=False)
    op.create_index(op.f('ix_resume_extractions_tenant_id'), 'resume_extractions', ['tenant_id'], unique=False)
    op.create_table('resume_claims',
    sa.Column('id', sa.String(), nullable=False),
    sa.Column('tenant_id', sa.String(), nullable=False),
    sa.Column('owner_user_id', sa.String(), nullable=False),
    sa.Column('document_id', sa.String(), nullable=False),
    sa.Column('extraction_id', sa.String(), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(), nullable=False),
    sa.Column('label', sa.String(), nullable=False),
    sa.Column('organization', sa.String(), nullable=True),
    sa.Column('period', sa.String(), nullable=True),
    sa.Column('normalized_skill', sa.String(), nullable=True),
    sa.Column('quote', sa.String(), nullable=False),
    sa.Column('evidence_status', sa.String(), nullable=False),
    sa.Column('review_status', sa.String(), nullable=False),
    sa.Column('corrected_label', sa.String(), nullable=True),
    sa.Column('reviewed_at', sa.DateTime(), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.ForeignKeyConstraint(['document_id'], ['resume_documents.id'], ),
    sa.ForeignKeyConstraint(['extraction_id'], ['resume_extractions.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_resume_claims_document_id'), 'resume_claims', ['document_id'], unique=False)
    op.create_index(op.f('ix_resume_claims_extraction_id'), 'resume_claims', ['extraction_id'], unique=False)
    op.create_index(op.f('ix_resume_claims_owner_user_id'), 'resume_claims', ['owner_user_id'], unique=False)
    op.create_index(op.f('ix_resume_claims_tenant_id'), 'resume_claims', ['tenant_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_resume_claims_tenant_id'), table_name='resume_claims')
    op.drop_index(op.f('ix_resume_claims_owner_user_id'), table_name='resume_claims')
    op.drop_index(op.f('ix_resume_claims_extraction_id'), table_name='resume_claims')
    op.drop_index(op.f('ix_resume_claims_document_id'), table_name='resume_claims')
    op.drop_table('resume_claims')
    op.drop_index(op.f('ix_resume_extractions_tenant_id'), table_name='resume_extractions')
    op.drop_index(op.f('ix_resume_extractions_status'), table_name='resume_extractions')
    op.drop_index(op.f('ix_resume_extractions_document_id'), table_name='resume_extractions')
    op.drop_index(op.f('ix_resume_extractions_brain_run_id'), table_name='resume_extractions')
    op.drop_table('resume_extractions')
    op.drop_index(op.f('ix_resume_documents_tenant_id'), table_name='resume_documents')
    op.drop_index(op.f('ix_resume_documents_owner_user_id'), table_name='resume_documents')
    op.drop_table('resume_documents')
    op.drop_index(op.f('ix_brain_webhook_receipts_run_id'), table_name='brain_webhook_receipts')
    op.drop_table('brain_webhook_receipts')
    op.drop_index(op.f('ix_brain_erasure_obligations_tenant_id'), table_name='brain_erasure_obligations')
    op.drop_table('brain_erasure_obligations')
