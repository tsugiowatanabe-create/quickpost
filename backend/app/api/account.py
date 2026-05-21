"""ユーザー自身のアカウント操作 (サブスク解約・アカウント削除)。"""
from datetime import datetime, timezone
from typing import Literal

import logging
from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel

from app.config import settings
from app.core.dependencies import CurrentUser, DbSession
from app.models import User
from app.models.enums import Plan
from app.schemas import UserRead

logger = logging.getLogger("blog_saas.account")

router = APIRouter(prefix="/account", tags=["account"])


class SubscriptionCancelRequest(BaseModel):
    mode: Literal["end_of_period", "immediate"] = "end_of_period"


class SubscriptionCancelResponse(BaseModel):
    ok: bool
    mode: str
    cancel_at_period_end: bool
    current_period_end: datetime | None
    user: UserRead


def _import_stripe():
    try:
        import stripe  # type: ignore
    except ImportError as e:  # pragma: no cover
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Stripe ライブラリがインストールされていません",
        ) from e
    if not settings.STRIPE_SECRET_KEY:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="サブスク管理が未設定です (STRIPE_SECRET_KEY が必要)",
        )
    stripe.api_key = settings.STRIPE_SECRET_KEY
    return stripe


@router.post(
    "/subscription/cancel",
    response_model=SubscriptionCancelResponse,
    summary="自分のサブスクリプションを解約 (期末まで有効/即時)",
)
def cancel_subscription(
    payload: SubscriptionCancelRequest,
    user: CurrentUser,
    db: DbSession,
) -> SubscriptionCancelResponse:
    if not user.stripe_subscription_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="有効なサブスクリプションがありません",
        )

    stripe = _import_stripe()

    try:
        if payload.mode == "immediate":
            sub = stripe.Subscription.delete(user.stripe_subscription_id)
            user.subscription_status = getattr(sub, "status", "canceled")
            user.subscription_cancel_at_period_end = False
            user.stripe_subscription_id = None
            user.subscription_current_period_end = None
            user.plan = Plan.FREE
        else:
            sub = stripe.Subscription.modify(
                user.stripe_subscription_id,
                cancel_at_period_end=True,
            )
            user.subscription_status = getattr(sub, "status", user.subscription_status)
            user.subscription_cancel_at_period_end = True
            cpe = getattr(sub, "current_period_end", None)
            if cpe:
                user.subscription_current_period_end = datetime.fromtimestamp(
                    int(cpe), tz=timezone.utc
                )
    except Exception as e:  # stripe.error.StripeError も含む
        logger.exception("Stripe cancel failed for user=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stripe API エラー: {e}",
        )

    db.commit()
    db.refresh(user)

    return SubscriptionCancelResponse(
        ok=True,
        mode=payload.mode,
        cancel_at_period_end=user.subscription_cancel_at_period_end,
        current_period_end=user.subscription_current_period_end,
        user=UserRead.model_validate(user),
    )


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="自分のアカウントを完全削除 (記事・設定なども全て削除)",
)
def delete_my_account(user: CurrentUser, db: DbSession) -> None:
    # 有効な Stripe サブスクが残っていれば、まずキャンセルを試みる
    if user.stripe_subscription_id and settings.STRIPE_SECRET_KEY:
        try:
            stripe = _import_stripe()
            stripe.Subscription.delete(user.stripe_subscription_id)
        except Exception:
            logger.exception(
                "Stripe cancel during account deletion failed for user=%s", user.id
            )

    # 管理者の最終 1 人を消さないようにする
    if user.is_admin:
        remaining_admins = (
            db.query(User)
            .filter(User.is_admin.is_(True), User.id != user.id)
            .count()
        )
        if remaining_admins == 0:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="最後の管理者アカウントは削除できません",
            )

    # cascade="all, delete-orphan" により関連レコード (articles / settings 等) は自動削除
    db.delete(user)
    db.commit()
