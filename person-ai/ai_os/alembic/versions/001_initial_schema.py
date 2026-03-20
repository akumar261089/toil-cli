"""Initial schema for Phase 1

Revision ID: 001_initial_schema
Revises:
Create Date: 2026-03-15 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '001_initial_schema'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Sessions table
    op.create_table(
        'sessions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('status', sa.String(50), default='active'),  # active, expired, closed
        sa.Column('metadata', postgresql.JSONB, default={}),
    )

    # Session memory table (Tier 2)
    op.create_table(
        'session_memory',
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('namespace', sa.String(100), nullable=False),
        sa.Column('key', sa.String(255), nullable=False),
        sa.Column('value', postgresql.JSONB, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint('session_id', 'namespace', 'key'),
        sa.ForeignKeyConstraint(['session_id'], ['sessions.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_session_memory_session', 'session_memory', ['session_id'])
    op.create_index('idx_session_memory_lookup', 'session_memory',
                    ['session_id', 'namespace', 'key'])

    # Audit log table
    op.create_table(
        'audit_log',
        sa.Column('id', sa.BigInteger(), primary_key=True, autoincrement=True),
        sa.Column('timestamp', sa.DateTime(timezone=True), server_default=sa.func.now(), index=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=True, index=True),
        sa.Column('user_id', sa.String(255), nullable=True),
        sa.Column('action_type', sa.String(100), nullable=False, index=True),
        sa.Column('action_details', postgresql.JSONB, default={}),
        sa.Column('risk_score', sa.Integer(), nullable=True),
        sa.Column('verdict', sa.String(50), nullable=True),  # allow, block, pending
        sa.Column('duration_ms', sa.Integer(), nullable=True),
    )
    op.create_index('idx_audit_log_timestamp', 'audit_log', ['timestamp'])
    op.create_index('idx_audit_log_session', 'audit_log', ['session_id', 'timestamp'])

    # Task results table
    op.create_table(
        'task_results',
        sa.Column('id', sa.String(255), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column('goal', sa.Text(), nullable=False),
        sa.Column('status', sa.String(50), default='pending'),  # pending, running, completed, failed
        sa.Column('result', postgresql.JSONB, nullable=True),
        sa.Column('cost_usd', sa.Numeric(10, 6), default=0.0),
        sa.Column('duration_ms', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('idx_task_results_session', 'task_results', ['session_id', 'created_at'])

    # Approval requests table (for human approval gate)
    op.create_table(
        'approval_requests',
        sa.Column('id', sa.String(255), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False, index=True),
        sa.Column('action_type', sa.String(100), nullable=False),
        sa.Column('action_details', postgresql.JSONB, nullable=False),
        sa.Column('risk_level', sa.Integer(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.String(50), default='pending'),  # pending, approved, denied, expired
        sa.Column('requested_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resolved_by', sa.String(255), nullable=True),
    )
    op.create_index('idx_approval_requests_session', 'approval_requests', ['session_id', 'status'])


def downgrade() -> None:
    op.drop_table('approval_requests')
    op.drop_table('task_results')
    op.drop_table('audit_log')
    op.drop_table('session_memory')
    op.drop_table('sessions')
