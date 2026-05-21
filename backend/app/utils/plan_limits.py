"""プラン制限ユーティリティ。月次本数チェックと expires_at の算出。

トライアル期間中 (`User.is_in_trial`) のユーザーは Pro プランと同じ権限が付与される。
"""

from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models import Article, Plan, User
from app.models.enums import PLAN_LIMITS, TRIAL_MONTHLY_ARTICLES


def effective_plan(user_or_plan) -> Plan:
    """User を渡すと effective_plan を返す。Plan が来たらそのまま。"""
    if isinstance(user_or_plan, User):
        return user_or_plan.effective_plan
    return user_or_plan


def monthly_article_count(db: Session, user_id: int, now: datetime | None = None) -> int:
    now = now or datetime.now(timezone.utc)
    start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    return (
        db.query(func.count(Article.id))
        .filter(Article.user_id == user_id, Article.created_at >= start_of_month)
        .scalar()
        or 0
    )


def monthly_quota(plan_or_user) -> int:
    # トライアル中は Pro 相当の機能を使えるが、本数だけは 20 本に制限する。
    if isinstance(plan_or_user, User) and plan_or_user.is_in_trial:
        return TRIAL_MONTHLY_ARTICLES
    plan = effective_plan(plan_or_user)
    return PLAN_LIMITS[plan]["monthly_articles"]


def has_quota_left(db: Session, user_id: int, plan_or_user) -> bool:
    return monthly_article_count(db, user_id) < monthly_quota(plan_or_user)


def compute_expires_at(plan_or_user, now: datetime | None = None) -> datetime | None:
    plan = effective_plan(plan_or_user)
    days = PLAN_LIMITS[plan]["retention_days"]
    if days is None:
        return None
    return (now or datetime.now(timezone.utc)) + timedelta(days=days)
