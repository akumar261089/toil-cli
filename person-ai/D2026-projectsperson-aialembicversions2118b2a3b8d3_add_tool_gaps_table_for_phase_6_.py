"""Add tool_gaps table for Phase 6 GapDetector

Revision ID: 2118b2a3b8d3
Revises: 19550e9e0cfb
Create Date: 2026-03-18 12:49:03.251179

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '2118b2a3b8d3'
down_revision: Union[str, None] = '19550e9e0cfb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create tool_gaps table
    op.create_table(
        'tool_gaps',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('frequency', sa.Integer(), nullable=False),
        sa.Column('first_detected', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('last_detected', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('related_performance_reports', postgresql.ARRAY(sa.String()), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, server_default='detected'),  # detected, generated, tested, validated, registered, rejected
        sa.Column('gap_metadata', postgresql.JSONB, nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
    )
    
    # Create indexes
    op.create_index('idx_tool_gaps_description', 'tool_gaps', ['description'])
    op.create_index('idx_tool_gaps_frequency', 'tool_gaps', ['frequency'])
    op.create_index('idx_tool_gaps_status', 'tool_gaps', ['status'])
    op.create_index('idx_tool_gaps_updated_at', 'tool_gaps', ['updated_at'])


def downgrade() -> None:
    op.drop_table('tool_gaps')
