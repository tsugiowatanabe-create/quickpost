import csv
import io
import re

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.core.dependencies import CurrentUser, DbSession
from app.models import Article, ArticleStatus, UserSettings, WpSite
from app.models.enums import PLAN_LIMITS, Plan
from app.schemas import (
    ArticleGenerateRequest,
    ArticleListItem,
    ArticlePublishRequest,
    ArticleRead,
    ArticleUpdate,
)
from app.services.claude_service import (
    claude_service,
    markdown_to_html,
    markdown_to_plaintext,
)
from app.services.publish_service import publish_article_to_site, resolve_site
from app.services.wordpress_service import WordPressError
from app.utils.plan_limits import (
    compute_expires_at,
    has_quota_left,
    monthly_article_count,
    monthly_quota,
)

router = APIRouter(prefix="/articles", tags=["articles"])

_HHMM_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")


class DailyAutoPostRequest(BaseModel):
    """プロプラン: 毎日自動生成・投稿の登録/解除リクエスト。"""

    enabled: bool
    time: str = Field(default="09:00", description="HH:MM 24h JST")
    topic: str = Field(default="", max_length=500)
    wp_site_id: int | None = None


class DailyAutoPostStatus(BaseModel):
    enabled: bool
    time: str
    topic: str
    wp_site_id: int | None = None


def _get_owned_article(db, article_id: int, user_id: int) -> Article:
    article = db.get(Article, article_id)
    if article is None or article.user_id != user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Article not found")
    return article


def _word_count(text: str | None) -> int:
    return len(text or "")


def _csv_response(rows, filename: str) -> StreamingResponse:
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL)
    writer.writerow(
        [
            "id",
            "title",
            "created_at",
            "status",
            "genre",
            "char_count",
            "wordpress_url",
            "content",
        ]
    )
    for a in rows:
        writer.writerow(
            [
                a.id,
                a.title or "",
                a.created_at.isoformat() if a.created_at else "",
                a.status.value if hasattr(a.status, "value") else (a.status or ""),
                a.genre or "",
                _word_count(a.content),
                a.wordpress_url or "",
                a.content or "",
            ]
        )
    buf.seek(0)
    # Excel が UTF-8 を読みやすいよう BOM 付き
    data = "﻿" + buf.getvalue()
    return StreamingResponse(
        iter([data]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("", response_model=list[ArticleListItem], summary="自分の記事一覧")
def list_articles(
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[ArticleListItem]:
    rows = (
        db.query(Article)
        .filter(Article.user_id == user.id)
        .order_by(Article.created_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    return [ArticleListItem.model_validate(a) for a in rows]


@router.get(
    "/export/csv",
    summary="自分の記事を CSV エクスポート",
)
def export_my_csv(user: CurrentUser, db: DbSession) -> StreamingResponse:
    rows = (
        db.query(Article)
        .filter(Article.user_id == user.id)
        .order_by(Article.created_at.desc())
        .all()
    )
    return _csv_response(rows, filename="quickpost_articles.csv")


@router.get(
    "/daily-auto-post",
    response_model=DailyAutoPostStatus,
    summary="毎日自動生成・投稿の現在の設定を取得 (プロ限定)",
)
def get_daily_auto_post(user: CurrentUser, db: DbSession) -> DailyAutoPostStatus:
    if user.effective_plan != Plan.PRO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Daily auto post is available only on the Pro plan",
        )
    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if s is None:
        return DailyAutoPostStatus(enabled=False, time="09:00", topic="", wp_site_id=None)
    return DailyAutoPostStatus(
        enabled=s.daily_auto_post_enabled,
        time=s.daily_auto_post_time or "09:00",
        topic=s.daily_auto_post_topic or "",
        wp_site_id=s.daily_auto_post_wp_site_id,
    )


@router.post(
    "/daily-auto-post",
    response_model=DailyAutoPostStatus,
    summary="毎日自動生成・投稿を登録/解除 (プロ限定・スケジュール cron を登録)",
)
def set_daily_auto_post(
    payload: DailyAutoPostRequest,
    user: CurrentUser,
    db: DbSession,
) -> DailyAutoPostStatus:
    if user.effective_plan != Plan.PRO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Daily auto post is available only on the Pro plan",
        )
    if not _HHMM_RE.match(payload.time or ""):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="time must be HH:MM (24h)",
        )
    if payload.enabled and not (payload.topic or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="topic is required when enabling daily auto post",
        )
    if payload.wp_site_id is not None:
        site = db.get(WpSite, payload.wp_site_id)
        if site is None or site.user_id != user.id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid wp_site_id",
            )

    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if s is None:
        s = UserSettings(user_id=user.id)
        db.add(s)

    s.daily_auto_post_enabled = payload.enabled
    s.daily_auto_post_time = payload.time
    s.daily_auto_post_topic = payload.topic or ""
    s.daily_auto_post_wp_site_id = payload.wp_site_id
    db.commit()
    db.refresh(s)

    return DailyAutoPostStatus(
        enabled=s.daily_auto_post_enabled,
        time=s.daily_auto_post_time,
        topic=s.daily_auto_post_topic or "",
        wp_site_id=s.daily_auto_post_wp_site_id,
    )


@router.get("/quota", summary="今月の生成枠の残り")
def get_quota(user: CurrentUser, db: DbSession) -> dict:
    used = monthly_article_count(db, user.id)
    effective = user.effective_plan
    total = monthly_quota(user)
    return {
        "plan": user.plan.value,
        "effective_plan": effective.value,
        "is_in_trial": user.is_in_trial,
        "trial_ends_at": user.trial_ends_at.isoformat() if user.trial_ends_at else None,
        "trial_days_remaining": user.trial_days_remaining,
        "is_trial_ending_soon": user.is_trial_ending_soon,
        "used": used,
        "limit": total,
        "remaining": max(0, total - used),
        # トライアルは Pro と同じ保存無制限。それ以外はプラン定義に従う。
        "retention_days": PLAN_LIMITS[effective]["retention_days"],
    }


@router.get("/{article_id}", response_model=ArticleRead, summary="記事詳細")
def read_article(article_id: int, user: CurrentUser, db: DbSession) -> ArticleRead:
    article = _get_owned_article(db, article_id, user.id)
    return ArticleRead.model_validate(article)


@router.get(
    "/{article_id}/export",
    summary="記事を HTML / プレーンテキスト形式で取得",
)
def export_article(
    article_id: int,
    user: CurrentUser,
    db: DbSession,
    format: str = Query(default="html", pattern="^(html|text)$"),
) -> dict:
    article = _get_owned_article(db, article_id, user.id)
    if format == "html":
        content = markdown_to_html(article.content)
    else:
        content = markdown_to_plaintext(article.content)
    return {
        "format": format,
        "title": article.title,
        "content": content,
    }


@router.post(
    "/generate",
    response_model=ArticleRead,
    status_code=status.HTTP_201_CREATED,
    summary="Claude で記事を生成して保存",
)
def generate_article(
    payload: ArticleGenerateRequest,
    user: CurrentUser,
    db: DbSession,
) -> ArticleRead:
    if not has_quota_left(db, user.id, user):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Monthly article quota exceeded for plan '{user.effective_plan.value}'",
        )

    user_settings: UserSettings | None = db.query(UserSettings).filter(
        UserSettings.user_id == user.id
    ).first()

    tone = payload.tone or (user_settings.default_tone if user_settings else "desumasu")
    word_count = payload.word_count or (
        user_settings.default_word_count if user_settings else 1500
    )
    language = payload.language or (
        user_settings.default_language if user_settings else "ja"
    )
    news_trends = (
        payload.news_trends
        if payload.news_trends is not None
        else (user_settings.news_trends_enabled if user_settings else False)
    )

    avoid_duplicates = (
        user_settings.avoid_duplicate_topics if user_settings else True
    )
    past_titles: list[str] = []
    if avoid_duplicates:
        rows = (
            db.query(Article.title)
            .filter(Article.user_id == user.id)
            .order_by(Article.created_at.desc())
            .limit(50)
            .all()
        )
        past_titles = [r[0] for r in rows if r[0]]

    try:
        generated = claude_service.generate_article(
            topic=payload.topic,
            keywords=payload.keywords,
            tone=tone,
            word_count=word_count,
            language=language,
            affiliate_slots=(user_settings.affiliate_slots if user_settings else None),
            header_template=(user_settings.header_template if user_settings else ""),
            footer_template=(user_settings.footer_template if user_settings else ""),
            internal_link_enabled=(
                user_settings.internal_link_enabled if user_settings else False
            ),
            internal_link_max=(
                user_settings.internal_link_max if user_settings else 0
            ),
            internal_link_rules=(
                user_settings.internal_link_rules if user_settings else None
            ),
            affiliate_insert_mode=(
                user_settings.affiliate_insert_mode if user_settings else "related"
            ),
            affiliate_insert_probability=(
                user_settings.affiliate_insert_probability if user_settings else 100
            ),
            seo_boost=payload.seo_boost,
            aeo_boost=payload.aeo_boost,
            news_trends=news_trends,
            fixed_prompt_instructions=(
                user_settings.fixed_prompt_instructions if user_settings else ""
            ),
            past_titles=past_titles,
        )
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )

    article = Article(
        user_id=user.id,
        title=generated["title"],
        content=generated["content"],
        meta_description=generated.get("meta_description"),
        keywords=", ".join(generated.get("keywords") or []),
        genre=payload.genre,
        status=ArticleStatus.GENERATED,
        expires_at=compute_expires_at(user),
    )
    db.add(article)
    db.commit()
    db.refresh(article)

    should_auto_publish = payload.auto_publish or (
        user_settings.auto_publish if user_settings else False
    )
    if should_auto_publish:
        site = resolve_site(db, user.id, payload.wp_site_id)
        if site is not None:
            eyecatch_mode = payload.eyecatch_mode or (
                user_settings.default_eyecatch_mode if user_settings else "random"
            )
            # 自動投稿で manual は無理なので random にフォールバック
            if eyecatch_mode == "manual" and payload.eyecatch_image_id is None:
                eyecatch_mode = "random"
            try:
                publish_article_to_site(
                    db,
                    article,
                    site,
                    "publish",
                    eyecatch_mode=eyecatch_mode,
                    eyecatch_image_id=payload.eyecatch_image_id,
                )
            except WordPressError:
                pass
        db.refresh(article)

    return ArticleRead.model_validate(article)


@router.patch("/{article_id}", response_model=ArticleRead, summary="記事を手動編集")
def update_article(
    article_id: int,
    payload: ArticleUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ArticleRead:
    article = _get_owned_article(db, article_id, user.id)
    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        setattr(article, key, value)
    db.commit()
    db.refresh(article)
    return ArticleRead.model_validate(article)


@router.delete(
    "/{article_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="記事を削除",
)
def delete_article(article_id: int, user: CurrentUser, db: DbSession) -> None:
    article = _get_owned_article(db, article_id, user.id)
    db.delete(article)
    db.commit()


@router.post(
    "/{article_id}/publish",
    response_model=ArticleRead,
    summary="記事を WordPress に投稿",
)
def publish_article(
    article_id: int,
    payload: ArticlePublishRequest,
    user: CurrentUser,
    db: DbSession,
) -> ArticleRead:
    article = _get_owned_article(db, article_id, user.id)
    site = resolve_site(db, user.id, payload.wp_site_id)
    if site is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="WordPress サイトが登録されていません",
        )

    user_settings = (
        db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    )
    eyecatch_mode = payload.eyecatch_mode or (
        user_settings.default_eyecatch_mode if user_settings else "random"
    )
    if eyecatch_mode == "manual" and payload.eyecatch_image_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="manual モードでは eyecatch_image_id が必要です",
        )

    try:
        publish_article_to_site(
            db,
            article,
            site,
            payload.status,
            eyecatch_mode=eyecatch_mode,
            eyecatch_image_id=payload.eyecatch_image_id,
        )
    except WordPressError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))
    db.refresh(article)
    return ArticleRead.model_validate(article)
