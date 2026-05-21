from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ArticleStatus


class ArticleGenerateRequest(BaseModel):
    """記事生成リクエスト。Claude に渡すパラメータ。"""

    topic: str = Field(min_length=1, max_length=500, description="記事のテーマ / 仮タイトル")
    keywords: list[str] = Field(default_factory=list, max_length=20)
    tone: str | None = Field(default=None, max_length=50, description="例: desumasu / dearu / gal / ...")
    word_count: int | None = Field(default=None, ge=200, le=10000)
    language: str | None = Field(default=None, max_length=10, description="例: ja / en")
    seo_boost: bool = Field(default=False, description="SEO 強化の指示を付与")
    aeo_boost: bool = Field(default=False, description="AEO (AI 検索最適化) の指示を付与")
    news_trends: bool | None = Field(
        default=None,
        description="最新動向・ニュース・バズワードを反映 (未指定なら設定のデフォルトを使用)",
    )
    auto_publish: bool = Field(default=False, description="生成後に WordPress に自動投稿")
    wp_site_id: int | None = Field(
        default=None,
        description="投稿先 WP サイト ID (未指定ならデフォルトサイト)",
    )
    genre: str | None = Field(default=None, max_length=100, description="ジャンル分類")
    eyecatch_mode: str | None = Field(
        default=None, description="自動投稿時のアイキャッチモード: random / manual / none"
    )
    eyecatch_image_id: int | None = Field(
        default=None, description="manual モード時の画像 ID"
    )


class ArticleUpdate(BaseModel):
    """生成済み記事を手動で編集する時の入力 (全項目optional)。"""

    title: str | None = Field(default=None, max_length=500)
    content: str | None = None
    meta_description: str | None = Field(default=None, max_length=500)
    keywords: str | None = Field(default=None, max_length=1000)
    genre: str | None = Field(default=None, max_length=100)


class ArticlePublishRequest(BaseModel):
    """記事を WordPress に投稿するリクエスト。"""

    status: str = Field(default="publish", description="publish / draft / future")
    wp_site_id: int | None = Field(
        default=None, description="投稿先 WP サイト (未指定ならデフォルト)"
    )
    eyecatch_mode: str | None = Field(
        default=None, description="random / manual / none"
    )
    eyecatch_image_id: int | None = Field(
        default=None, description="manual モード時の画像 ID"
    )


class ArticleListItem(BaseModel):
    """一覧画面用の軽量レスポンス (本文除外)。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: ArticleStatus
    wordpress_post_id: int | None
    wp_site_id: int | None = None
    genre: str | None = None
    created_at: datetime
    expires_at: datetime | None


class ArticleRead(BaseModel):
    """詳細レスポンス。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    title: str
    content: str
    meta_description: str | None
    keywords: str | None
    genre: str | None = None
    status: ArticleStatus
    wordpress_post_id: int | None
    wordpress_url: str | None
    wp_site_id: int | None = None
    expires_at: datetime | None
    created_at: datetime
    updated_at: datetime
