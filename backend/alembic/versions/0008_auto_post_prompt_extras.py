"""Quickpost: user_settings に自動投稿用プロンプト詳細設定とデフォルト ON/OFF を追加

Revision ID: 0008_auto_post_prompt_extras
Revises: 0007_trial_period
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision: str = "0008_auto_post_prompt_extras"
down_revision: Union[str, None] = "0007_trial_period"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column(
            "fixed_prompt_instructions",
            sa.Text(),
            nullable=False,
            server_default="",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "random_genres",
            JSONB(),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "random_tones",
            JSONB(),
            nullable=False,
            server_default="[]",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "auto_post_hour",
            sa.Integer(),
            nullable=False,
            server_default="3",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "default_auto_publish",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "default_use_trending",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )

    # 既存ユーザーの auto_publish / news_trends_enabled をデフォルトとして引き継ぐ
    op.execute(
        """
        UPDATE user_settings
           SET default_auto_publish = auto_publish,
               default_use_trending = news_trends_enabled
        """
    )

    # 既存の HH:MM 設定から hour を抽出して auto_post_hour にコピー
    op.execute(
        """
        UPDATE user_settings
           SET auto_post_hour = CAST(SPLIT_PART(daily_auto_post_time, ':', 1) AS INTEGER)
         WHERE daily_auto_post_time ~ '^[0-9]{1,2}:[0-9]{2}$'
        """
    )


def downgrade() -> None:
    op.drop_column("user_settings", "default_use_trending")
    op.drop_column("user_settings", "default_auto_publish")
    op.drop_column("user_settings", "auto_post_hour")
    op.drop_column("user_settings", "random_tones")
    op.drop_column("user_settings", "random_genres")
    op.drop_column("user_settings", "fixed_prompt_instructions")
