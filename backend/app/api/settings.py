from fastapi import APIRouter, HTTPException, status
from pydantic import BaseModel, Field

from app.core.dependencies import CurrentUser, DbSession
from app.core.encryption import decrypt_secret, encrypt_secret
from app.models import UserSettings
from app.schemas import UserSettingsRead, UserSettingsUpdate
from app.services.claude_service import claude_service
from app.services.wordpress_service import wordpress_service

router = APIRouter(prefix="/settings", tags=["settings"])


class HtmlConvertRequest(BaseModel):
    text: str = Field(min_length=1, max_length=20000)


class HtmlConvertResponse(BaseModel):
    html: str


def _to_read(s: UserSettings) -> UserSettingsRead:
    return UserSettingsRead(
        wp_site_url=s.wp_site_url,
        wp_username=s.wp_username,
        has_wp_password=bool(s.wp_password_encrypted),
        default_tone=s.default_tone,
        default_word_count=s.default_word_count,
        default_language=s.default_language,
        auto_publish=s.auto_publish,
        news_trends_enabled=s.news_trends_enabled,
        affiliate_slots=s.affiliate_slots or [],
        affiliate_insert_mode=s.affiliate_insert_mode,
        affiliate_insert_probability=s.affiliate_insert_probability,
        default_eyecatch_mode=s.default_eyecatch_mode or "random",
        header_template=s.header_template or "",
        footer_template=s.footer_template or "",
        internal_link_enabled=s.internal_link_enabled,
        internal_link_max=s.internal_link_max,
        internal_link_rules=s.internal_link_rules or [],
        daily_auto_post_enabled=s.daily_auto_post_enabled,
        daily_auto_post_time=s.daily_auto_post_time,
        daily_auto_post_topic=s.daily_auto_post_topic or "",
        fixed_prompt_instructions=s.fixed_prompt_instructions or "",
        random_genres=list(s.random_genres or []),
        random_tones=list(s.random_tones or []),
        auto_post_hour=s.auto_post_hour if s.auto_post_hour is not None else 3,
        default_auto_publish=s.default_auto_publish,
        default_use_trending=s.default_use_trending,
        avoid_duplicate_topics=s.avoid_duplicate_topics,
        created_at=s.created_at,
        updated_at=s.updated_at,
    )


def _get_or_create_settings(db, user_id: int) -> UserSettings:
    s = db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
    if s is None:
        s = UserSettings(user_id=user_id)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


@router.get("", response_model=UserSettingsRead, summary="自分の設定を取得")
def read_settings(user: CurrentUser, db: DbSession) -> UserSettingsRead:
    s = _get_or_create_settings(db, user.id)
    return _to_read(s)


@router.put("", response_model=UserSettingsRead, summary="設定を更新 (wp_password は自動暗号化)")
def update_settings(
    payload: UserSettingsUpdate,
    user: CurrentUser,
    db: DbSession,
) -> UserSettingsRead:
    s = _get_or_create_settings(db, user.id)
    data = payload.model_dump(exclude_unset=True)

    if "wp_site_url" in data and data["wp_site_url"] is not None:
        s.wp_site_url = str(data["wp_site_url"])
    elif "wp_site_url" in data:
        s.wp_site_url = None

    if "wp_username" in data:
        s.wp_username = data["wp_username"]

    if "wp_password" in data:
        plain = data["wp_password"]
        s.wp_password_encrypted = encrypt_secret(plain) if plain else None

    for key in (
        "default_tone",
        "default_word_count",
        "default_language",
        "auto_publish",
        "news_trends_enabled",
    ):
        if key in data and data[key] is not None:
            setattr(s, key, data[key])

    # 新フィールド。None は据え置き、それ以外 (空配列・空文字列含む) は明示的に上書きできる。
    if "affiliate_slots" in data and data["affiliate_slots"] is not None:
        s.affiliate_slots = data["affiliate_slots"]
    if "affiliate_insert_mode" in data and data["affiliate_insert_mode"] is not None:
        s.affiliate_insert_mode = data["affiliate_insert_mode"]
    if (
        "affiliate_insert_probability" in data
        and data["affiliate_insert_probability"] is not None
    ):
        s.affiliate_insert_probability = data["affiliate_insert_probability"]
    if "default_eyecatch_mode" in data and data["default_eyecatch_mode"] is not None:
        s.default_eyecatch_mode = data["default_eyecatch_mode"]
    if "header_template" in data and data["header_template"] is not None:
        s.header_template = data["header_template"]
    if "footer_template" in data and data["footer_template"] is not None:
        s.footer_template = data["footer_template"]
    if "internal_link_enabled" in data and data["internal_link_enabled"] is not None:
        s.internal_link_enabled = data["internal_link_enabled"]
    if "internal_link_max" in data and data["internal_link_max"] is not None:
        s.internal_link_max = data["internal_link_max"]
    if "internal_link_rules" in data and data["internal_link_rules"] is not None:
        s.internal_link_rules = data["internal_link_rules"]
    if "daily_auto_post_enabled" in data and data["daily_auto_post_enabled"] is not None:
        s.daily_auto_post_enabled = data["daily_auto_post_enabled"]
    if "daily_auto_post_time" in data and data["daily_auto_post_time"] is not None:
        s.daily_auto_post_time = data["daily_auto_post_time"]
    if "daily_auto_post_topic" in data and data["daily_auto_post_topic"] is not None:
        s.daily_auto_post_topic = data["daily_auto_post_topic"]

    if "fixed_prompt_instructions" in data and data["fixed_prompt_instructions"] is not None:
        s.fixed_prompt_instructions = data["fixed_prompt_instructions"]
    if "random_genres" in data and data["random_genres"] is not None:
        s.random_genres = data["random_genres"]
    if "random_tones" in data and data["random_tones"] is not None:
        s.random_tones = data["random_tones"]
    if "auto_post_hour" in data and data["auto_post_hour"] is not None:
        s.auto_post_hour = data["auto_post_hour"]
    if "default_auto_publish" in data and data["default_auto_publish"] is not None:
        s.default_auto_publish = data["default_auto_publish"]
    if "default_use_trending" in data and data["default_use_trending"] is not None:
        s.default_use_trending = data["default_use_trending"]
    if "avoid_duplicate_topics" in data and data["avoid_duplicate_topics"] is not None:
        s.avoid_duplicate_topics = data["avoid_duplicate_topics"]

    db.commit()
    db.refresh(s)
    return _to_read(s)


@router.post(
    "/templates/to-html",
    response_model=HtmlConvertResponse,
    summary="定型文テキストを Claude で HTML 片に変換",
)
def convert_template_to_html(
    payload: HtmlConvertRequest,
    user: CurrentUser,
) -> HtmlConvertResponse:
    try:
        html = claude_service.convert_to_html(payload.text)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=str(e),
        )
    return HtmlConvertResponse(html=html)


@router.post(
    "/wordpress/verify",
    summary="保存中の WordPress 資格情報で疎通確認",
)
def verify_wordpress(user: CurrentUser, db: DbSession) -> dict:
    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if (
        s is None
        or not s.wp_site_url
        or not s.wp_username
        or not s.wp_password_encrypted
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="WordPress credentials are not configured",
        )
    ok = wordpress_service.verify_credentials(
        s.wp_site_url, s.wp_username, decrypt_secret(s.wp_password_encrypted)
    )
    return {"ok": ok}
