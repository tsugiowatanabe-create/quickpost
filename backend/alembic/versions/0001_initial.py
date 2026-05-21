"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-05-19

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    plan_enum = postgresql.ENUM(
        "free", "standard", "pro", name="plan_enum", create_type=False
    )
    article_status_enum = postgresql.ENUM(
        "draft", "generated", "published", "failed",
        name="article_status_enum",
        create_type=False,
    )
    plan_enum.create(op.get_bind(), checkfirst=True)
    article_status_enum.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("hashed_password", sa.String(length=255), nullable=False),
        sa.Column("plan", plan_enum, nullable=False, server_default="free"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
        sa.Column("is_admin", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=False)

    op.create_table(
        "articles",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("meta_description", sa.String(length=500), nullable=True),
        sa.Column("keywords", sa.String(length=1000), nullable=True),
        sa.Column("status", article_status_enum, nullable=False, server_default="draft"),
        sa.Column("wordpress_post_id", sa.Integer(), nullable=True),
        sa.Column("wordpress_url", sa.String(length=1000), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_articles_user_id", ondelete="CASCADE"),
    )
    op.create_index("ix_articles_user_id", "articles", ["user_id"], unique=False)
    op.create_index("ix_articles_expires_at", "articles", ["expires_at"], unique=False)

    op.create_table(
        "user_settings",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("wp_site_url", sa.String(length=500), nullable=True),
        sa.Column("wp_username", sa.String(length=255), nullable=True),
        sa.Column("wp_password_encrypted", sa.String(length=1000), nullable=True),
        sa.Column("default_tone", sa.String(length=50), nullable=False, server_default="neutral"),
        sa.Column("default_word_count", sa.Integer(), nullable=False, server_default="1500"),
        sa.Column("default_language", sa.String(length=10), nullable=False, server_default="ja"),
        sa.Column("auto_publish", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_user_settings_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_user_settings_user_id"),
    )

    op.create_table(
        "seo_keywords",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("keyword", sa.String(length=255), nullable=False),
        sa.Column("search_volume", sa.Integer(), nullable=True),
        sa.Column("difficulty", sa.Float(), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name="fk_seo_keywords_user_id", ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "keyword", name="uq_seo_keywords_user_keyword"),
    )
    op.create_index("ix_seo_keywords_user_id", "seo_keywords", ["user_id"], unique=False)
    op.create_index("ix_seo_keywords_keyword", "seo_keywords", ["keyword"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_seo_keywords_keyword", table_name="seo_keywords")
    op.drop_index("ix_seo_keywords_user_id", table_name="seo_keywords")
    op.drop_table("seo_keywords")

    op.drop_table("user_settings")

    op.drop_index("ix_articles_expires_at", table_name="articles")
    op.drop_index("ix_articles_user_id", table_name="articles")
    op.drop_table("articles")

    op.drop_index("ix_users_email", table_name="users")
    op.drop_table("users")

    postgresql.ENUM(name="article_status_enum").drop(op.get_bind(), checkfirst=True)
    postgresql.ENUM(name="plan_enum").drop(op.get_bind(), checkfirst=True)
