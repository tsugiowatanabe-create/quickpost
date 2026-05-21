from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    # WordPress 連携
    wp_site_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    wp_username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    # Fernet 暗号化済みの値を保存する（平文は絶対に入れない）
    wp_password_encrypted: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # 記事生成のデフォルト
    default_tone: Mapped[str] = mapped_column(String(50), default="desumasu", nullable=False)
    default_word_count: Mapped[int] = mapped_column(Integer, default=1500, nullable=False)
    default_language: Mapped[str] = mapped_column(String(10), default="ja", nullable=False)
    auto_publish: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    # 最新動向・ニュース・バズワードを記事に反映する
    news_trends_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )

    # アフィリエイト枠 (最大 10)。要素は {"label": str, "code": str, "placement": "header"|"footer"|"inline"}
    affiliate_slots: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, server_default="[]", default=list
    )
    # アフィリエイト挿入モード: "related" | "probability" | "always"
    affiliate_insert_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="related", default="related"
    )
    # 確率指定モード時の挿入確率 (10〜100)
    affiliate_insert_probability: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="100", default=100
    )

    # アイキャッチのデフォルトモード: "random" | "none" | "manual"
    # 自動投稿系では "random" / "none" のみ意味を持つ (manual は手動投稿時に都度選択)。
    default_eyecatch_mode: Mapped[str] = mapped_column(
        String(20), nullable=False, server_default="random", default="random"
    )

    # 定型文 (生成記事の本文に前後に差し込む)
    header_template: Mapped[str] = mapped_column(Text, nullable=False, server_default="", default="")
    footer_template: Mapped[str] = mapped_column(Text, nullable=False, server_default="", default="")

    # プロプラン: 1 日 1 回の自動生成・投稿設定
    daily_auto_post_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )
    daily_auto_post_time: Mapped[str] = mapped_column(
        String(5), nullable=False, server_default="09:00", default="09:00"
    )
    daily_auto_post_topic: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="", default=""
    )
    daily_auto_post_wp_site_id: Mapped[int | None] = mapped_column(
        Integer,
        ForeignKey("wp_sites.id", ondelete="SET NULL"),
        nullable=True,
    )

    # 自動投稿用プロンプト詳細設定
    fixed_prompt_instructions: Mapped[str] = mapped_column(
        Text, nullable=False, server_default="", default=""
    )
    random_genres: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default="[]", default=list
    )
    random_tones: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, server_default="[]", default=list
    )
    auto_post_hour: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="3", default=3
    )

    # 記事生成画面の初期値として使うデフォルト ON/OFF
    default_auto_publish: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )
    default_use_trending: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )

    # 過去記事との重複 (テーマ・切り口・タイトル) を避ける (デフォルト ON)
    avoid_duplicate_topics: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="true", default=True
    )

    # 内部リンク自動挿入
    internal_link_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default="false", default=False
    )
    internal_link_max: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default="3", default=3
    )
    # 要素は {"keyword": str, "url": str}
    internal_link_rules: Mapped[list[dict]] = mapped_column(
        JSONB, nullable=False, server_default="[]", default=list
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship(back_populates="settings")
