"""自動投稿スケジューラ。

毎分:
- プロプランの「1 日 1 回 自動生成・投稿」(user_settings.daily_auto_post_*) を確認
- 投稿カレンダーの ScheduledArticle (pending) で scheduled_at <= now のものを処理

毎日 22:00 (Asia/Tokyo):
- トライアル終了 3 日前のユーザーに通知メールを送信
"""

from __future__ import annotations

import logging
import random
from datetime import datetime, timedelta, timezone

from apscheduler.schedulers.background import BackgroundScheduler

from app.database import SessionLocal
from app.models import (
    Article,
    ArticleStatus,
    ScheduleStatus,
    ScheduledArticle,
    User,
    UserSettings,
    WpSite,
)
from app.models.enums import Plan
from app.services import email_service
from app.services.claude_service import claude_service
from app.services.publish_service import publish_article_to_site, resolve_site
from app.services.wordpress_service import WordPressError
from app.utils.plan_limits import compute_expires_at, has_quota_left

logger = logging.getLogger(__name__)


def _pick_random_tone(s: UserSettings | None) -> str:
    if s is not None:
        tones = [t for t in (s.random_tones or []) if t]
        if tones:
            return random.choice(tones)
        return s.default_tone or "desumasu"
    return "desumasu"


def _pick_random_genre(s: UserSettings | None) -> str | None:
    if s is None:
        return None
    genres = [g for g in (s.random_genres or []) if g]
    if not genres:
        return None
    return random.choice(genres)


def _generate_article(db, user: User, s: UserSettings, topic: str) -> Article | None:
    if not has_quota_left(db, user.id, user):
        logger.info("auto-post skipped (quota exceeded) user_id=%s", user.id)
        return None
    tone = _pick_random_tone(s)
    genre = _pick_random_genre(s)
    effective_topic = (
        f"{topic} (ジャンル: {genre})" if genre and topic else (genre or topic)
    )
    past_titles: list[str] = []
    if s is None or s.avoid_duplicate_topics:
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
            topic=effective_topic,
            keywords=[],
            tone=tone,
            word_count=s.default_word_count if s else 1500,
            language=s.default_language if s else "ja",
            affiliate_slots=s.affiliate_slots if s else None,
            header_template=s.header_template if s else "",
            footer_template=s.footer_template if s else "",
            internal_link_enabled=s.internal_link_enabled if s else False,
            internal_link_max=s.internal_link_max if s else 0,
            internal_link_rules=s.internal_link_rules if s else None,
            affiliate_insert_mode=s.affiliate_insert_mode if s else "related",
            affiliate_insert_probability=s.affiliate_insert_probability if s else 100,
            seo_boost=True,
            aeo_boost=False,
            news_trends=(s.default_use_trending or s.news_trends_enabled) if s else False,
            fixed_prompt_instructions=s.fixed_prompt_instructions if s else "",
            past_titles=past_titles,
        )
    except RuntimeError:
        logger.exception("auto-post: article generation failed user_id=%s", user.id)
        return None

    article = Article(
        user_id=user.id,
        title=generated["title"],
        content=generated["content"],
        meta_description=generated.get("meta_description"),
        keywords=", ".join(generated.get("keywords") or []),
        genre=genre,
        status=ArticleStatus.GENERATED,
        expires_at=compute_expires_at(user),
    )
    db.add(article)
    db.commit()
    db.refresh(article)
    return article


def _run_daily_post_for_user(db, user: User, s: UserSettings) -> None:
    topic = (s.daily_auto_post_topic or "").strip()
    if not topic:
        logger.info("daily auto-post skipped (no topic) user_id=%s", user.id)
        return

    article = _generate_article(db, user, s, topic)
    if article is None:
        return

    site = resolve_site(db, user.id, s.daily_auto_post_wp_site_id)
    if site is None:
        logger.info("daily auto-post: no WP site configured user_id=%s", user.id)
        return
    mode = (s.default_eyecatch_mode or "random")
    if mode == "manual":
        # 自動投稿で手動選択はできないので random にフォールバック
        mode = "random"
    try:
        publish_article_to_site(
            db, article, site, "publish", eyecatch_mode=mode
        )
    except WordPressError:
        logger.exception("daily auto-post: WP publish failed user_id=%s", user.id)


def _run_scheduled_articles(db) -> None:
    now = datetime.now(timezone.utc)
    rows = (
        db.query(ScheduledArticle)
        .filter(
            ScheduledArticle.status == ScheduleStatus.PENDING,
            ScheduledArticle.scheduled_at <= now,
        )
        .all()
    )
    for sched in rows:
        user = db.get(User, sched.user_id)
        if user is None or not user.is_active:
            sched.status = ScheduleStatus.CANCELLED
            db.commit()
            continue

        s = (
            db.query(UserSettings)
            .filter(UserSettings.user_id == user.id)
            .first()
        )

        try:
            article: Article | None = None
            if sched.article_id is not None:
                article = db.get(Article, sched.article_id)
                if article is None or article.user_id != user.id:
                    sched.status = ScheduleStatus.FAILED
                    sched.last_error = "Article not found"
                    db.commit()
                    continue
            else:
                topic = (sched.topic or sched.title or "").strip()
                if not topic:
                    sched.status = ScheduleStatus.FAILED
                    sched.last_error = "No topic for generation"
                    db.commit()
                    continue
                article = _generate_article(db, user, s, topic)
                if article is None:
                    sched.status = ScheduleStatus.FAILED
                    sched.last_error = "Generation failed"
                    db.commit()
                    continue
                sched.article_id = article.id

            site = resolve_site(db, user.id, sched.wp_site_id)
            if site is None:
                sched.status = ScheduleStatus.FAILED
                sched.last_error = "No WordPress site configured"
                db.commit()
                continue

            mode = (s.default_eyecatch_mode if s else "random") or "random"
            if mode == "manual":
                mode = "random"
            try:
                publish_article_to_site(
                    db, article, site, "publish", eyecatch_mode=mode
                )
                sched.status = ScheduleStatus.PUBLISHED
                sched.last_error = None
                db.commit()
            except WordPressError as e:
                sched.status = ScheduleStatus.FAILED
                sched.last_error = str(e)[:1000]
                db.commit()
        except Exception as e:
            logger.exception("scheduled article tick failed id=%s", sched.id)
            sched.status = ScheduleStatus.FAILED
            sched.last_error = str(e)[:1000]
            try:
                db.commit()
            except Exception:
                db.rollback()


def _tick() -> None:
    """毎分呼ばれる。"""
    db = SessionLocal()
    try:
        # 1) 1日1回 自動生成 (auto_post_hour で時刻を判定。分は :00 のみ発火)
        now = datetime.now()
        rows: list = []
        if now.minute == 0:
            rows = (
                db.query(UserSettings, User)
                .join(User, User.id == UserSettings.user_id)
                .filter(
                    UserSettings.daily_auto_post_enabled.is_(True),
                    UserSettings.auto_post_hour == now.hour,
                    User.is_active.is_(True),
                )
                .all()
            )
        for s, user in rows:
            # トライアル中ユーザーも Pro 相当として自動投稿を許可
            if user.effective_plan != Plan.PRO:
                continue
            try:
                _run_daily_post_for_user(db, user, s)
            except Exception:
                logger.exception("daily auto-post tick failed user_id=%s", user.id)

        # 2) カレンダー予約
        _run_scheduled_articles(db)
    finally:
        db.close()


def _notify_trial_ending_soon() -> None:
    """毎日 22:00 (Asia/Tokyo) に実行。

    現在の plan が FREE で、trial_ends_at が今から 2.5〜3.5 日後の窓に入る
    アクティブユーザーに通知メールを送る (二重送信を避けるため 1 日 1 回想定)。
    """
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        window_start = now + timedelta(days=2, hours=12)
        window_end = now + timedelta(days=3, hours=12)
        users = (
            db.query(User)
            .filter(
                User.is_active.is_(True),
                User.plan == Plan.FREE,
                User.trial_ends_at.isnot(None),
                User.trial_ends_at >= window_start,
                User.trial_ends_at <= window_end,
            )
            .all()
        )
        for user in users:
            try:
                email_service.send_trial_ending_email(user.email, user.trial_ends_at)
            except Exception:
                logger.exception(
                    "trial-ending email failed user_id=%s", user.id
                )
    finally:
        db.close()


_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        return
    sched = BackgroundScheduler(timezone="Asia/Tokyo")
    sched.add_job(
        _tick, "cron", minute="*", id="quickpost_tick", replace_existing=True
    )
    sched.add_job(
        _notify_trial_ending_soon,
        "cron",
        hour=22,
        minute=0,
        id="quickpost_trial_notify",
        replace_existing=True,
    )
    sched.start()
    _scheduler = sched
    logger.info("quickpost scheduler started")


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is None:
        return
    _scheduler.shutdown(wait=False)
    _scheduler = None
