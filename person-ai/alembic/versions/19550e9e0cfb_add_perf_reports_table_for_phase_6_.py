"""Add perf_reports table for Phase 6 PerfAnalyzer

Revision ID: 19550e9e0cfb
Revises: f467a95b21dd
Create Date: 2026-03-18 11:14:13.258217

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '19550e9e0cfb'
down_revision: Union[str, None] = 'f467a95b21dd'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
