"""WP サイト + アイキャッチ込みの投稿ロジック。

複数 API ハンドラ・スケジューラから共通利用する。

アイキャッチモード:
- "random": 登録済み画像からランダムに 1 枚
- "manual": 指定された eyecatch_image_id の画像
- "none": 画像なし

画像未登録 / アップロード失敗時は画像なしで投稿する (要件通り)。
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models import Article, ArticleStatus, EyecatchImage, WpSite
from app.services import eyecatch_service
from app.services.wordpress_service import WordPressError, wordpress_service

logger = logging.getLogger(__name__)


def resolve_site(
    db: Session,
    user_id: int,
    wp_site_id: int | None,
) -> WpSite | None:
    """指定 site_id が無効なら default、なければ最初の 1 件を返す。"""
    if wp_site_id is not None:
        site = db.get(WpSite, wp_site_id)
        if site is not None and site.user_id == user_id:
            return site
    return (
        db.query(WpSite)
        .filter(WpSite.user_id == user_id)
        .order_by(WpSite.is_default.desc(), WpSite.created_at.asc())
        .first()
    )


def _resolve_eyecatch(
    db: Session,
    user_id: int,
    mode: str,
    image_id: int | None,
) -> EyecatchImage | None:
    if mode == "none":
        return None
    if mode == "manual":
        if image_id is None:
            return None
        img = db.get(EyecatchImage, image_id)
        if img is None or img.user_id != user_id:
            return None
        return img
    # default: random
    rows = db.query(EyecatchImage).filter(EyecatchImage.user_id == user_id).all()
    return eyecatch_service.pick_random(rows)


def publish_article_to_site(
    db: Session,
    article: Article,
    site: WpSite,
    status_value: str = "publish",
    eyecatch_mode: str = "random",
    eyecatch_image_id: int | None = None,
) -> None:
    """article を site に投稿し、article.status / URL / wp_site_id を更新する。"""
    mode = eyecatch_mode if eyecatch_mode in ("random", "manual", "none") else "random"
    img = _resolve_eyecatch(db, article.user_id, mode, eyecatch_image_id)

    wp_media_id: int | None = None
    if img is not None:
        path = eyecatch_service.stored_path(img.user_id, img.stored_name)
        wp_media_id = wordpress_service.upload_media(
            site_url=site.site_url,
            username=site.username,
            encrypted_password=site.password_encrypted,
            file_path=path,
            mime_type=img.mime_type,
        )

    try:
        result = wordpress_service.publish_post(
            site_url=site.site_url,
            username=site.username,
            encrypted_password=site.password_encrypted,
            title=article.title,
            content=article.content,
            status=status_value,
            featured_media_id=wp_media_id,
        )
    except WordPressError:
        article.status = ArticleStatus.FAILED
        db.commit()
        raise

    article.status = ArticleStatus.PUBLISHED
    article.wordpress_post_id = result.get("id")
    article.wordpress_url = result.get("link")
    article.wp_site_id = site.id
    article.updated_at = datetime.now(timezone.utc)
    db.commit()
