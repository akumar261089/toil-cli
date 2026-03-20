"""Add eval_records table for Phase 6 EvalStore

Revision ID: f467a95b21dd
Revises: 002_phase2_cognitive_brain
Create Date: 2026-03-18 11:07:06.248242

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'f467a95b21dd'
down_revision: Union[str, None] = '002_phase2_cognitive_brain'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
