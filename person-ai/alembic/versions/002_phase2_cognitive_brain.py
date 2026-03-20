"""Phase 2: Cognitive Brain Schema

Revision ID: 002_phase2_cognitive_brain
Revises: 001_initial_schema
Create Date: 2026-03-15 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision: str = '002_phase2_cognitive_brain'
down_revision: Union[str, None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # =============================================================================
    # Goals Table
    # =============================================================================
    op.create_table(
        'goals',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('session_id', sa.String(255), nullable=False, index=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('user_priority', sa.Integer(), nullable=False, default=5),
        sa.Column('deadline', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(50), nullable=False, default='pending'),
        sa.Column('computed_priority', sa.Float(), nullable=False, default=0.0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('metadata', postgresql.JSONB, default={}),
    )
    op.create_index('idx_goals_user', 'goals', ['user_id', 'status'])
    op.create_index('idx_goals_session', 'goals', ['session_id'])
    op.create_index('idx_goals_priority', 'goals', ['computed_priority'])
    op.create_index('idx_goals_status', 'goals', ['status'])

    # =============================================================================
    # Goal Conflicts Table
    # =============================================================================
    op.create_table(
        'goal_conflicts',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('goal_id', sa.String(50), nullable=False, index=True),
        sa.Column('conflicting_goal_ids', postgresql.ARRAY(sa.String(50)), default=[]),
        sa.Column('severity', sa.String(20), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('suggested_resolution', sa.Text(), nullable=True),
        sa.Column('detected_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('resolved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('resolution', sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(['goal_id'], ['goals.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_conflicts_goal', 'goal_conflicts', ['goal_id'])
    op.create_index('idx_conflicts_severity', 'goal_conflicts', ['severity'])

    # =============================================================================
    # Tasks Table (Phase 2 enhanced)
    # =============================================================================
    # First drop the old tasks table if it exists
    op.drop_table('tasks', checkfirst=True)

    op.create_table(
        'tasks',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('goal_id', sa.String(50), nullable=False, index=True),
        sa.Column('description', sa.Text(), nullable=False),
        sa.Column('input_schema', postgresql.JSONB, default={}),
        sa.Column('output_schema', postgresql.JSONB, default={}),
        sa.Column('tool_hints', postgresql.ARRAY(sa.String(100)), default=[]),
        sa.Column('agent_type', sa.String(100), nullable=True),
        sa.Column('estimated_duration', sa.Integer(), default=60),
        sa.Column('status', sa.String(50), nullable=False, default='pending'),
        sa.Column('retry_count', sa.Integer(), default=0),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('result', postgresql.JSONB, nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
        sa.Column('metadata', postgresql.JSONB, default={}),
        sa.ForeignKeyConstraint(['goal_id'], ['goals.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_tasks_goal', 'tasks', ['goal_id', 'status'])
    op.create_index('idx_tasks_status', 'tasks', ['status'])

    # =============================================================================
    # Task Dependencies Table
    # =============================================================================
    op.create_table(
        'task_dependencies',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('from_task_id', sa.String(50), nullable=False, index=True),
        sa.Column('to_task_id', sa.String(50), nullable=False, index=True),
        sa.Column('dependency_type', sa.String(20), nullable=False, default='hard'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['from_task_id'], ['tasks.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['to_task_id'], ['tasks.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_deps_from', 'task_dependencies', ['from_task_id'])
    op.create_index('idx_deps_to', 'task_dependencies', ['to_task_id'])

    # =============================================================================
    # Task Graphs Table
    # =============================================================================
    op.create_table(
        'task_graphs',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('goal_id', sa.String(50), nullable=False, unique=True),
        sa.Column('graph_data', postgresql.JSONB, nullable=False),
        sa.Column('critical_path', postgresql.ARRAY(sa.String(50)), default=[]),
        sa.Column('estimated_duration', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['goal_id'], ['goals.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_graphs_goal', 'task_graphs', ['goal_id'])

    # =============================================================================
    # Task Status History Table
    # =============================================================================
    op.create_table(
        'task_status_history',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('task_id', sa.String(50), nullable=False, index=True),
        sa.Column('from_status', sa.String(50), nullable=True),
        sa.Column('to_status', sa.String(50), nullable=False),
        sa.Column('reason', sa.Text(), nullable=True),
        sa.Column('changed_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.ForeignKeyConstraint(['task_id'], ['tasks.id'], ondelete='CASCADE'),
    )
    op.create_index('idx_status_history_task', 'task_status_history', ['task_id', 'changed_at'])

    # =============================================================================
    # Reasoning Traces Table
    # =============================================================================
    op.create_table(
        'reasoning_traces',
        sa.Column('trace_id', sa.String(50), primary_key=True),
        sa.Column('query', sa.Text(), nullable=False),
        sa.Column('strategy', sa.String(50), nullable=True),
        sa.Column('steps', postgresql.JSONB, default=[]),
        sa.Column('final_answer', sa.Text(), nullable=True),
        sa.Column('final_confidence', sa.Float(), nullable=True),
        sa.Column('session_id', sa.String(255), nullable=True, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('metadata', postgresql.JSONB, default={}),
    )
    op.create_index('idx_traces_session', 'reasoning_traces', ['session_id'])
    op.create_index('idx_traces_strategy', 'reasoning_traces', ['strategy'])
    op.create_index('idx_traces_created', 'reasoning_traces', ['created_at'])


def downgrade() -> None:
    # Drop in reverse order to respect foreign key constraints
    op.drop_table('reasoning_traces')
    op.drop_table('task_status_history')
    op.drop_table('task_graphs')
    op.drop_table('task_dependencies')
    op.drop_table('tasks')
    op.drop_table('goal_conflicts')
    op.drop_table('goals')

    # Recreate original tasks table
    op.create_table(
        'tasks',
        sa.Column('id', sa.String(50), primary_key=True),
        sa.Column('session_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('goal', sa.Text(), nullable=False),
        sa.Column('status', sa.String(50), default='pending'),
        sa.Column('priority', sa.Integer(), default=5),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now()),
        sa.Column('started_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('completed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('result', postgresql.JSONB, nullable=True),
        sa.Column('error', sa.Text(), nullable=True),
    )
