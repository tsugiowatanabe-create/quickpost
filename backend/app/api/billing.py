"""Stripe Checkout / Webhook エンドポイント。

POST /api/billing/create-checkout-session
POST /api/billing/webhook

ユーザーがプラン (standard/pro) を選択すると Checkout セッションを発行する。
Webhook では checkout.session.completed / customer.subscription.updated /
customer.subscription.deleted の 3 イベントを処理し、users.plan と
stripe_subscription_id 等を自動更新する。
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Literal

from fastapi import APIRouter, Header, HTTPException, Request, status
from pydantic import BaseModel

from app.config import settings
from app.core.dependencies import CurrentUser, DbSession
from app.database import SessionLocal
from app.models import User
from app.models.enums import Plan
from app.services import email_service

logger = logging.getLogger("blog_saas.billing")

router = APIRouter(prefix="/api/billing", tags=["billing"])


PLAN_LABEL = {
    Plan.STANDARD: ("スタンダード", "¥980 / 月"),
    Plan.PRO: ("プロ", "¥2,980 / 月"),
}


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


def _price_id_for(plan: Plan) -> str:
    if plan == Plan.STANDARD:
        pid = settings.STRIPE_PRICE_STANDARD
    elif plan == Plan.PRO:
        pid = settings.STRIPE_PRICE_PRO
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Free プランは Checkout の対象外です",
        )
    if not pid:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Stripe Price ID が未設定です (plan={plan.value})",
        )
    return pid


class CheckoutSessionRequest(BaseModel):
    plan: Literal["standard", "pro"]


class CheckoutSessionResponse(BaseModel):
    url: str
    session_id: str


@router.post(
    "/create-checkout-session",
    response_model=CheckoutSessionResponse,
    summary="Stripe Checkout セッションを発行する",
)
def create_checkout_session(
    payload: CheckoutSessionRequest,
    user: CurrentUser,
    db: DbSession,
) -> CheckoutSessionResponse:
    stripe = _import_stripe()
    plan = Plan(payload.plan)
    price_id = _price_id_for(plan)

    base = (settings.FRONTEND_BASE_URL or "http://localhost:5173").rstrip("/")
    success_url = f"{base}/dashboard?checkout=success&session_id={{CHECKOUT_SESSION_ID}}"
    cancel_url = f"{base}/pricing?checkout=cancel"

    try:
        kwargs: dict = dict(
            mode="subscription",
            payment_method_types=["card"],
            line_items=[{"price": price_id, "quantity": 1}],
            success_url=success_url,
            cancel_url=cancel_url,
            client_reference_id=str(user.id),
            metadata={"user_id": str(user.id), "plan": plan.value},
            subscription_data={
                "metadata": {"user_id": str(user.id), "plan": plan.value},
            },
        )
        if user.stripe_customer_id:
            kwargs["customer"] = user.stripe_customer_id
        else:
            kwargs["customer_email"] = user.email
        session = stripe.checkout.Session.create(**kwargs)
    except Exception as e:
        logger.exception("Stripe checkout session failed for user=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stripe API エラー: {e}",
        )

    return CheckoutSessionResponse(url=session.url, session_id=session.id)


# ---------------------------------------------------------------------------
# Webhook
# ---------------------------------------------------------------------------

def _ts_to_dt(ts) -> datetime | None:
    if not ts:
        return None
    return datetime.fromtimestamp(int(ts), tz=timezone.utc)


def _plan_from_price_id(price_id: str | None) -> Plan | None:
    if not price_id:
        return None
    if settings.STRIPE_PRICE_STANDARD and price_id == settings.STRIPE_PRICE_STANDARD:
        return Plan.STANDARD
    if settings.STRIPE_PRICE_PRO and price_id == settings.STRIPE_PRICE_PRO:
        return Plan.PRO
    return None


def _find_user_by_subscription(db, sub_id: str) -> User | None:
    if not sub_id:
        return None
    return db.query(User).filter(User.stripe_subscription_id == sub_id).first()


def _find_user_by_customer(db, customer_id: str) -> User | None:
    if not customer_id:
        return None
    return db.query(User).filter(User.stripe_customer_id == customer_id).first()


def _apply_subscription_to_user(user: User, sub: dict, plan: Plan | None) -> None:
    user.stripe_subscription_id = sub.get("id") or user.stripe_subscription_id
    user.subscription_status = sub.get("status")
    user.subscription_cancel_at_period_end = bool(sub.get("cancel_at_period_end"))
    user.subscription_current_period_end = _ts_to_dt(sub.get("current_period_end"))
    customer = sub.get("customer")
    if isinstance(customer, str):
        user.stripe_customer_id = customer
    if plan is not None:
        user.plan = plan


def _handle_checkout_completed(db, session: dict) -> None:
    stripe = _import_stripe()
    user_id_ref = session.get("client_reference_id") or (
        (session.get("metadata") or {}).get("user_id")
    )
    user: User | None = None
    if user_id_ref:
        try:
            user = db.get(User, int(user_id_ref))
        except (TypeError, ValueError):
            user = None
    if user is None:
        customer_id = session.get("customer")
        if customer_id:
            user = _find_user_by_customer(db, customer_id)
    if user is None:
        logger.warning("checkout.session.completed: user not resolvable session=%s", session.get("id"))
        return

    sub_id = session.get("subscription")
    if not sub_id:
        return
    try:
        sub = stripe.Subscription.retrieve(sub_id)
        sub_dict = sub.to_dict() if hasattr(sub, "to_dict") else dict(sub)
    except Exception:
        logger.exception("Failed to retrieve subscription %s", sub_id)
        return

    items = (sub_dict.get("items") or {}).get("data") or []
    price_id = (items[0].get("price") or {}).get("id") if items else None
    plan = _plan_from_price_id(price_id) or (
        Plan((session.get("metadata") or {}).get("plan"))
        if (session.get("metadata") or {}).get("plan")
        else None
    )

    _apply_subscription_to_user(user, sub_dict, plan)
    db.commit()
    db.refresh(user)

    # 開始完了メール
    try:
        label, price_label = PLAN_LABEL.get(plan or user.plan, (str(plan or user.plan), ""))
        email_service.send_subscription_started_email(
            to_email=user.email,
            plan_label=label,
            price_label=price_label,
            next_billing_at=user.subscription_current_period_end,
        )
    except Exception:
        logger.exception("send_subscription_started_email failed user=%s", user.id)


def _handle_subscription_updated(db, sub: dict) -> None:
    sub_id = sub.get("id")
    user = _find_user_by_subscription(db, sub_id) or _find_user_by_customer(db, sub.get("customer", ""))
    if user is None:
        meta_user = (sub.get("metadata") or {}).get("user_id")
        if meta_user:
            try:
                user = db.get(User, int(meta_user))
            except (TypeError, ValueError):
                user = None
    if user is None:
        logger.warning("customer.subscription.updated: user not found sub=%s", sub_id)
        return

    items = (sub.get("items") or {}).get("data") or []
    price_id = (items[0].get("price") or {}).get("id") if items else None
    plan = _plan_from_price_id(price_id) or user.plan

    _apply_subscription_to_user(user, sub, plan)
    db.commit()


def _handle_subscription_deleted(db, sub: dict) -> None:
    sub_id = sub.get("id")
    user = _find_user_by_subscription(db, sub_id)
    if user is None:
        user = _find_user_by_customer(db, sub.get("customer", ""))
    if user is None:
        logger.warning("customer.subscription.deleted: user not found sub=%s", sub_id)
        return

    access_until = _ts_to_dt(sub.get("current_period_end")) or user.subscription_current_period_end

    user.subscription_status = sub.get("status") or "canceled"
    user.subscription_cancel_at_period_end = False
    user.stripe_subscription_id = None
    user.plan = Plan.FREE
    user.subscription_current_period_end = access_until
    db.commit()
    db.refresh(user)

    try:
        email_service.send_subscription_canceled_email(
            to_email=user.email,
            access_until=access_until,
        )
    except Exception:
        logger.exception("send_subscription_canceled_email failed user=%s", user.id)


@router.post(
    "/webhook",
    summary="Stripe からの Webhook を受信",
    include_in_schema=False,
)
async def stripe_webhook(
    request: Request,
    stripe_signature: str | None = Header(default=None, alias="Stripe-Signature"),
) -> dict:
    stripe = _import_stripe()
    payload = await request.body()

    # 署名検証 (WEBHOOK_SECRET が設定されていれば必須)
    event: dict
    if settings.STRIPE_WEBHOOK_SECRET:
        if not stripe_signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing Stripe-Signature header",
            )
        try:
            event_obj = stripe.Webhook.construct_event(
                payload=payload,
                sig_header=stripe_signature,
                secret=settings.STRIPE_WEBHOOK_SECRET,
            )
            event = event_obj.to_dict() if hasattr(event_obj, "to_dict") else dict(event_obj)
        except Exception as e:
            logger.warning("Stripe webhook signature verification failed: %s", e)
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid signature",
            )
    else:
        # 開発用フォールバック (本番では必ず WEBHOOK_SECRET を設定すること)
        import json
        try:
            event = json.loads(payload.decode("utf-8"))
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid payload: {e}",
            )

    etype = event.get("type")
    data_object = ((event.get("data") or {}).get("object")) or {}
    logger.info("Stripe webhook received: %s", etype)

    db = SessionLocal()
    try:
        if etype == "checkout.session.completed":
            _handle_checkout_completed(db, data_object)
        elif etype == "customer.subscription.updated":
            _handle_subscription_updated(db, data_object)
        elif etype == "customer.subscription.deleted":
            _handle_subscription_deleted(db, data_object)
        else:
            logger.info("Stripe webhook ignored: %s", etype)
    except Exception:
        logger.exception("Stripe webhook handler failed type=%s", etype)
        db.rollback()
    finally:
        db.close()

    return {"received": True}
