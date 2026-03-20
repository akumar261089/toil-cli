"""Add perf_reports table for Phase 6 PerfAnalyzer

Revision ID: 19550e9e0cfb
Revises: f467a95b21dd
Create Date: 2026-03-18 11:14:13.258217

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '19550e9e0cfb'
down_revision: Union[str, None] = 'f467a95b21dd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create perf_reports table
    op.create_table(
        'perf_reports',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('goal_id', sa.String(255), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), index=True),
        sa.Column('report_data', postgresql.JSONB, nullable=False),
    )
    
    # Create indexes
    op.create_index('idx_perf_reports_goal_id', 'perf_reports', ['goal_id'])
    op.create_index('idx_perf_reports_created_at', 'perf_reports', ['created_at'])


def downgrade() -> None:
    op.drop_table('perf_reports')
