"""Add tool_gaps table for Phase 6 GapDetector

Revision ID: 2118b2a3b8d3
Revises: 19550e9e0cfb
Create Date: 2026-03-18 12:49:03.251179

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '2118b2a3b8d3'
down_revision: Union[str, None] = '19550e9e0cfb'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
