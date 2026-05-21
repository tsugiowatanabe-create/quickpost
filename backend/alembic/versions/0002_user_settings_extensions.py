"""user_settings に アフィリエイト / 定型文 / 内部リンク を追加

Revision ID: 0002_user_settings_extensions
Revises: 0001_initial
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002_user_settings_extensions"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_settings",
        sa.Column(
            "affiliate_slots",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column("header_template", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "user_settings",
        sa.Column("footer_template", sa.Text(), nullable=False, server_default=""),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "internal_link_enabled",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "internal_link_max",
            sa.Integer(),
            nullable=False,
            server_default="3",
        ),
    )
    op.add_column(
        "user_settings",
        sa.Column(
            "internal_link_rules",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=False,
            server_default=sa.text("'[]'::jsonb"),
        ),
    )


def downgrade() -> None:
    op.drop_column("user_settings", "internal_link_rules")
    op.drop_column("user_settings", "internal_link_max")
    op.drop_column("user_settings", "internal_link_enabled")
    op.drop_column("user_settings", "footer_template")
    op.drop_column("user_settings", "header_template")
    op.drop_column("user_settings", "affiliate_slots")
