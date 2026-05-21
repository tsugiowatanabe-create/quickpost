"""Quickpost: news_trends / affiliate_insert / daily_auto_post を追加

Revision ID: 0003_quickpost_features
Revises: 0002_user_settings_extensions
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_quickpost_features"
down_revision: Union[str, None] = "0002_user_settings_extensions"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column(
            "news_trends_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "affiliate_insert_mode",
            sa.String(length=20),
            nullable=False,
            server_default="related",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "affiliate_insert_probability",
            sa.Integer(),
            nullable=False,
            server_default="100",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "daily_auto_post_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "daily_auto_post_time",
            sa.String(length=5),
            nullable=False,
            server_default="09:00",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "daily_auto_post_topic",
            sa.Text(),
            nullable=False,
            server_default="",
        ),
    )

    # 旧トーン値を新スキーマにマッピング (UI と整合させる)
    op.execute(
        """
        UPDATE user_settings
           SET default_tone = CASE default_tone
                WHEN 'neutral'      THEN 'desumasu'
                WHEN 'formal'       THEN 'business'
                WHEN 'casual'       THEN 'female_student'
                WHEN 'friendly'     THEN 'mom'
                WHEN 'professional' THEN 'business'
                ELSE default_tone
           END
         WHERE default_tone IN ('neutral','formal','casual','friendly','professional')
        """
    )


def downgrade() -> None:
    op.drop_column("user_settings", "daily_auto_post_topic")
    op.drop_column("user_settings", "daily_auto_post_time")
    op.drop_column("user_settings", "daily_auto_post_enabled")
    op.drop_column("user_settings", "affiliate_insert_probability")
    op.drop_column("user_settings", "affiliate_insert_mode")
    op.drop_column("user_settings", "news_trends_enabled")
