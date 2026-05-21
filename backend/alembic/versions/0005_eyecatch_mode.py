"""Quickpost: default_eyecatch_mode を user_settings に追加

Revision ID: 0005_eyecatch_mode
Revises: 0004_multi_wp_calendar_eyecatch
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_eyecatch_mode"
down_revision: Union[str, None] = "0004_multi_wp_calendar_eyecatch"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column(
            "default_eyecatch_mode",
            sa.String(length=20),
            nullable=False,
            server_default="random",
        ),
    )


def downgrade() -> None:
    op.drop_column("user_settings", "default_eyecatch_mode")
