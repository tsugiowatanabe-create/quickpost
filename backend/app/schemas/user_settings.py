from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl

AFFILIATE_SLOT_MAX = 10
INTERNAL_LINK_RULE_MAX = 50


class AffiliateSlot(BaseModel):
    """アフィリエイトコード 1 枠分。code には広告タグ HTML をそのまま入れる。"""

    label: str = Field(default="", max_length=100, description="管理用ラベル")
    code: str = Field(default="", max_length=4000, description="広告 HTML / スクリプト")
    placement: Literal["header", "footer", "inline"] = Field(
        default="inline", description="記事内での挿入位置"
    )


class InternalLinkRule(BaseModel):
    """内部リンク 1 ルール。keyword に一致した語を url に自動リンクする。"""

    keyword: str = Field(min_length=1, max_length=100)
    url: str = Field(min_length=1, max_length=1000)


class UserSettingsUpdate(BaseModel):
    """設定更新の入力。wp_password は平文で受け取り、サーバー側で Fernet 暗号化する。"""

    wp_site_url: HttpUrl | None = None
    wp_username: str | None = Field(default=None, max_length=255)
    wp_password: str | None = Field(default=None, max_length=255, description="平文 / 保存時に暗号化される")

    default_tone: str | None = Field(default=None, max_length=50)
    default_word_count: int | None = Field(default=None, ge=200, le=10000)
    default_language: str | None = Field(default=None, max_length=10)
    auto_publish: bool | None = None
    news_trends_enabled: bool | None = None

    # 新フィールド (PATCH 的に PUT する: None なら据え置き)
    affiliate_slots: list[AffiliateSlot] | None = Field(
        default=None, max_length=AFFILIATE_SLOT_MAX
    )
    affiliate_insert_mode: Literal["related", "probability", "always"] | None = None
    affiliate_insert_probability: int | None = Field(default=None, ge=10, le=100)
    default_eyecatch_mode: Literal["random", "none", "manual"] | None = None
    header_template: str | None = Field(default=None, max_length=20000)
    footer_template: str | None = Field(default=None, max_length=20000)
    internal_link_enabled: bool | None = None
    internal_link_max: int | None = Field(default=None, ge=0, le=20)
    internal_link_rules: list[InternalLinkRule] | None = Field(
        default=None, max_length=INTERNAL_LINK_RULE_MAX
    )

    # プロプラン: 毎日自動生成・投稿
    daily_auto_post_enabled: bool | None = None
    daily_auto_post_time: str | None = Field(
        default=None, max_length=5, description="HH:MM 24h"
    )
    daily_auto_post_topic: str | None = Field(default=None, max_length=500)

    # 自動投稿用プロンプト詳細設定
    fixed_prompt_instructions: str | None = Field(default=None, max_length=4000)
    random_genres: list[str] | None = Field(default=None, max_length=50)
    random_tones: list[str] | None = Field(default=None, max_length=50)
    auto_post_hour: int | None = Field(default=None, ge=0, le=23)

    # 記事生成画面の初期 ON/OFF
    default_auto_publish: bool | None = None
    default_use_trending: bool | None = None

    # 過去記事との重複を避ける
    avoid_duplicate_topics: bool | None = None


class UserSettingsRead(BaseModel):
    """設定読取レスポンス。wp_password は絶対に返さず、設定済みかどうかだけ返す。"""

    model_config = ConfigDict(from_attributes=True)

    wp_site_url: str | None
    wp_username: str | None
    has_wp_password: bool

    default_tone: str
    default_word_count: int
    default_language: str
    auto_publish: bool
    news_trends_enabled: bool

    affiliate_slots: list[AffiliateSlot]
    affiliate_insert_mode: Literal["related", "probability", "always"]
    affiliate_insert_probability: int
    default_eyecatch_mode: Literal["random", "none", "manual"]
    header_template: str
    footer_template: str
    internal_link_enabled: bool
    internal_link_max: int
    internal_link_rules: list[InternalLinkRule]

    daily_auto_post_enabled: bool
    daily_auto_post_time: str
    daily_auto_post_topic: str

    fixed_prompt_instructions: str
    random_genres: list[str]
    random_tones: list[str]
    auto_post_hour: int
    default_auto_publish: bool
    default_use_trending: bool
    avoid_duplicate_topics: bool

    created_at: datetime
    updated_at: datetime
