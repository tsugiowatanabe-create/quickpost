import logging
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, status

from app.config import settings
from app.core.dependencies import CurrentUser, DbSession
from app.core.security import create_access_token, hash_password, verify_password
from app.models import User, UserSettings
from app.schemas import Token, UserCreate, UserLogin, UserRead
from app.services import email_service

logger = logging.getLogger("blog_saas.auth")

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=Token,
    status_code=status.HTTP_201_CREATED,
    summary="新規ユーザー登録",
)
def register(payload: UserCreate, db: DbSession) -> Token:
    existing = db.query(User).filter(User.email == payload.email).first()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    trial_ends_at = datetime.now(timezone.utc) + timedelta(days=30)
    user = User(
        email=payload.email,
        hashed_password=hash_password(payload.password),
        trial_ends_at=trial_ends_at,
    )
    db.add(user)
    db.flush()  # user.id を確定させる

    db.add(UserSettings(user_id=user.id))
    db.commit()
    db.refresh(user)

    # ウェルカムメール (SendGrid 未設定でも例外は発生しない実装)
    try:
        email_service.send_welcome_email(user.email, user.trial_ends_at)
    except Exception:
        logger.exception("welcome email failed user_id=%s", user.id)

    token = create_access_token(subject=user.id)
    return Token(
        access_token=token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.post(
    "/login",
    response_model=Token,
    summary="メールアドレス + パスワードでログイン",
)
def login(payload: UserLogin, db: DbSession) -> Token:
    user = db.query(User).filter(User.email == payload.email).first()
    if user is None or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled",
        )

    token = create_access_token(subject=user.id)
    return Token(
        access_token=token,
        expires_in=settings.JWT_ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserRead.model_validate(user),
    )


@router.get(
    "/me",
    response_model=UserRead,
    summary="現在ログイン中のユーザー情報を返す",
)
def read_me(current_user: CurrentUser) -> UserRead:
    return UserRead.model_validate(current_user)
