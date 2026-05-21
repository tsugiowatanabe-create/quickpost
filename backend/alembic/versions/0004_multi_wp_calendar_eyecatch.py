"""Quickpost: wp_sites / scheduled_articles / eyecatch_images / article.wp_site_id, genre

Revision ID: 0004_multi_wp_calendar_eyecatch
Revises: 0003_quickpost_features
Create Date: 2026-05-21

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0004_multi_wp_calendar_eyecatch"
down_revision: Union[str, None] = "0003_quickpost_features"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    schedule_status_enum = postgresql.ENUM(
        "pending", "published", "failed", "cancelled",
        name="schedule_status_enum",
        create_type=False,
    )
    schedule_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "wp_sites",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("site_url", sa.String(length=500), nullable=False),
        sa.Column("username", sa.String(length=255), nullable=False),
        sa.Column("password_encrypted", sa.String(length=1000), nullable=False),
        sa.Column(
            "is_default",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_wp_sites_user_id", "wp_sites", ["user_id"], unique=False)

    op.create_table(
        "scheduled_articles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("article_id", sa.Integer(), nullable=True),
        sa.Column("wp_site_id", sa.Integer(), nullable=True),
        sa.Column("topic", sa.Text(), nullable=False, server_default=""),
        sa.Column("title", sa.String(length=500), nullable=True),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "status",
            schedule_status_enum,
            nullable=False,
            server_default="pending",
        ),
        sa.Column("last_error", sa.Text(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["article_id"], ["articles.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["wp_site_id"], ["wp_sites.id"], ondelete="SET NULL"),
    )
    op.create_index(
        "ix_scheduled_articles_user_id", "scheduled_articles", ["user_id"], unique=False
    )
    op.create_index(
        "ix_scheduled_articles_article_id",
        "scheduled_articles",
        ["article_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheduled_articles_wp_site_id",
        "scheduled_articles",
        ["wp_site_id"],
        unique=False,
    )
    op.create_index(
        "ix_scheduled_articles_scheduled_at",
        "scheduled_articles",
        ["scheduled_at"],
        unique=False,
    )
    op.create_index(
        "ix_scheduled_articles_status",
        "scheduled_articles",
        ["status"],
        unique=False,
    )

    op.create_table(
        "eyecatch_images",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("stored_name", sa.String(length=255), nullable=False),
        sa.Column("original_name", sa.String(length=500), nullable=False),
        sa.Column("mime_type", sa.String(length=100), nullable=False),
        sa.Column("byte_size", sa.Integer(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )
    op.create_index(
        "ix_eyecatch_images_user_id", "eyecatch_images", ["user_id"], unique=False
    )

    op.add_column("articles", sa.Column("genre", sa.String(length=100), nullable=True))
    op.add_column("articles", sa.Column("wp_site_id", sa.Integer(), nullable=True))
    op.create_foreign_key(
        "fk_articles_wp_site_id",
        "articles",
        "wp_sites",
        ["wp_site_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index("ix_articles_wp_site_id", "articles", ["wp_site_id"], unique=False)

    op.add_column(
        "user_settings",
        sa.Column("daily_auto_post_wp_site_id", sa.Integer(), nullable=True),
    )
    op.create_foreign_key(
        "fk_user_settings_daily_auto_post_wp_site_id",
        "user_settings",
        "wp_sites",
        ["daily_auto_post_wp_site_id"],
        ["id"],
        ondelete="SET NULL",
    )

    # 既存 user_settings.wp_* を wp_sites の最初の 1 件として移行
    op.execute(
        """
        INSERT INTO wp_sites (
            user_id, name, site_url, username, password_encrypted, is_default
        )
        SELECT user_id,
               'デフォルトサイト',
               wp_site_url,
               wp_username,
               wp_password_encrypted,
               TRUE
          FROM user_settings
         WHERE wp_site_url IS NOT NULL
           AND wp_username IS NOT NULL
           AND wp_password_encrypted IS NOT NULL
        """
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_user_settings_daily_auto_post_wp_site_id",
        "user_settings",
        type_="foreignkey",
    )
    op.drop_column("user_settings", "daily_auto_post_wp_site_id")

    op.drop_index("ix_articles_wp_site_id", table_name="articles")
    op.drop_constraint("fk_articles_wp_site_id", "articles", type_="foreignkey")
    op.drop_column("articles", "wp_site_id")
    op.drop_column("articles", "genre")

    op.drop_index("ix_eyecatch_images_user_id", table_name="eyecatch_images")
    op.drop_table("eyecatch_images")

    op.drop_index("ix_scheduled_articles_status", table_name="scheduled_articles")
    op.drop_index("ix_scheduled_articles_scheduled_at", table_name="scheduled_articles")
    op.drop_index("ix_scheduled_articles_wp_site_id", table_name="scheduled_articles")
    op.drop_index("ix_scheduled_articles_article_id", table_name="scheduled_articles")
    op.drop_index("ix_scheduled_articles_user_id", table_name="scheduled_articles")
    op.drop_table("scheduled_articles")

    op.drop_index("ix_wp_sites_user_id", table_name="wp_sites")
    op.drop_table("wp_sites")

    postgresql.ENUM(name="schedule_status_enum").drop(op.get_bind(), checkfirst=True)
