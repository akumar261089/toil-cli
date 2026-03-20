"""Add eval_records table for Phase 6 EvalStore

Revision ID: f467a95b21dd
Revises: 002_phase2_cognitive_brain
Create Date: 2026-03-18 11:07:06.248242

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = 'f467a95b21dd'
down_revision: Union[str, None] = '002_phase2_cognitive_brain'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create eval_records table
    op.create_table(
        'eval_records',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('skill_name', sa.String(255), nullable=False, index=True),
        sa.Column('version', sa.String(50), nullable=False),
        sa.Column('inputs', postgresql.JSONB, nullable=False),
        sa.Column('outputs', postgresql.JSONB, nullable=True),
        sa.Column('expected_outputs', postgresql.JSONB, nullable=True),
        sa.Column('score', sa.Float(), nullable=False),
        sa.Column('scoring_method', sa.String(50), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), index=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column('goal_id', sa.String(255), nullable=True, index=True),
    )
    
    # Create indexes
    op.create_index('idx_eval_records_skill_version', 'eval_records', ['skill_name', 'version'])
    op.create_index('idx_eval_records_created_at', 'eval_records', ['created_at'])


def downgrade() -> None:
    op.drop_table('eval_records')
