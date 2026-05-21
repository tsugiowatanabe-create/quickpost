from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.models import Article, ScheduledArticle, ScheduleStatus, WpSite
from app.schemas import (
    ScheduledArticleCreate,
    ScheduledArticleRead,
    ScheduledArticleUpdate,
)

router = APIRouter(prefix="/calendar", tags=["calendar"])


def _to_read(s: ScheduledArticle) -> ScheduledArticleRead:
    return ScheduledArticleRead(
        id=s.id,
        article_id=s.article_id,
        wp_site_id=s.wp_site_id,
        wp_site_name=s.wp_site.name if s.wp_site else None,
        topic=s.topic or "",
        title=s.title,
        scheduled_at=s.scheduled_at,
        status=s.status,
        last_error=s.last_error,
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


def _get_owned(db, schedule_id: int, user_id: int) -> ScheduledArticle:
    s = db.get(ScheduledArticle, schedule_id)
    if s is None or s.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Schedule not found"
        )
    return s


def _validate_site(db, wp_site_id: int | None, user_id: int) -> None:
    if wp_site_id is None:
        return
    site = db.get(WpSite, wp_site_id)
    if site is None or site.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid wp_site_id",
        )


def _validate_article(db, article_id: int | None, user_id: int) -> None:
    if article_id is None:
        return
    a = db.get(Article, article_id)
    if a is None or a.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid article_id",
        )


@router.get(
    "",
    response_model=list[ScheduledArticleRead],
    summary="スケジュール一覧 (期間指定可)",
)
def list_schedules(
    user: CurrentUser,
    db: DbSession,
    start: datetime | None = Query(default=None),
    end: datetime | None = Query(default=None),
) -> list[ScheduledArticleRead]:
    q = db.query(ScheduledArticle).filter(ScheduledArticle.user_id == user.id)
    if start is not None:
        q = q.filter(ScheduledArticle.scheduled_at >= start)
    if end is not None:
        q = q.filter(ScheduledArticle.scheduled_at <= end)
    rows = q.order_by(ScheduledArticle.scheduled_at.asc()).all()
    return [_to_read(s) for s in rows]


@router.post(
    "",
    response_model=ScheduledArticleRead,
    status_code=status.HTTP_201_CREATED,
    summary="スケジュールを作成",
)
def create_schedule(
    payload: ScheduledArticleCreate,
    user: CurrentUser,
    db: DbSession,
) -> ScheduledArticleRead:
    if payload.article_id is None and not (payload.topic or "").strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="article_id か topic のどちらかが必要です",
        )
    _validate_site(db, payload.wp_site_id, user.id)
    _validate_article(db, payload.article_id, user.id)

    s = ScheduledArticle(
        user_id=user.id,
        article_id=payload.article_id,
        wp_site_id=payload.wp_site_id,
        topic=payload.topic or "",
        title=payload.title,
        scheduled_at=payload.scheduled_at,
        status=ScheduleStatus.PENDING,
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return _to_read(s)


@router.get(
    "/{schedule_id}",
    response_model=ScheduledArticleRead,
    summary="スケジュール詳細",
)
def get_schedule(
    schedule_id: int, user: CurrentUser, db: DbSession
) -> ScheduledArticleRead:
    return _to_read(_get_owned(db, schedule_id, user.id))


@router.patch(
    "/{schedule_id}",
    response_model=ScheduledArticleRead,
    summary="スケジュールを編集",
)
def update_schedule(
    schedule_id: int,
    payload: ScheduledArticleUpdate,
    user: CurrentUser,
    db: DbSession,
) -> ScheduledArticleRead:
    s = _get_owned(db, schedule_id, user.id)
    data = payload.model_dump(exclude_unset=True)

    if "wp_site_id" in data:
        _validate_site(db, data["wp_site_id"], user.id)
        s.wp_site_id = data["wp_site_id"]
    if "topic" in data and data["topic"] is not None:
        s.topic = data["topic"]
    if "title" in data:
        s.title = data["title"]
    if "scheduled_at" in data and data["scheduled_at"] is not None:
        s.scheduled_at = data["scheduled_at"]
        # 過去のものを再スケジュールしたら pending に戻す
        if s.status == ScheduleStatus.FAILED and s.scheduled_at > datetime.now(
            timezone.utc
        ):
            s.status = ScheduleStatus.PENDING
            s.last_error = None
    if "status" in data and data["status"] is not None:
        s.status = data["status"]

    db.commit()
    db.refresh(s)
    return _to_read(s)


@router.delete(
    "/{schedule_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="スケジュールを削除",
)
def delete_schedule(
    schedule_id: int, user: CurrentUser, db: DbSession
) -> None:
    s = _get_owned(db, schedule_id, user.id)
    db.delete(s)
    db.commit()
