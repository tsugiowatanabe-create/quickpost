"""Quickpost: user_settings に過去記事との重複を避けるフラグを追加

Revision ID: 0009_avoid_duplicate_topics
Revises: 0008_auto_post_prompt_extras
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009_avoid_duplicate_topics"
down_revision: Union[str, None] = "0008_auto_post_prompt_extras"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column(
            "avoid_duplicate_topics",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("true"),
        ),
    )


def downgrade() -> None:
    op.drop_column("user_settings", "avoid_duplicate_topics")
