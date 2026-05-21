from fastapi import APIRouter, HTTPException, status

from app.core.dependencies import CurrentUser, DbSession
from app.core.encryption import decrypt_secret, encrypt_secret
from app.models import WpSite
from app.schemas import WpSiteCreate, WpSiteRead, WpSiteUpdate
from app.schemas.wp_site import WP_SITE_MAX
from app.services.wordpress_service import wordpress_service

router = APIRouter(prefix="/wp-sites", tags=["wp-sites"])


def _to_read(s: WpSite) -> WpSiteRead:
    return WpSiteRead.model_validate(s)


def _get_owned(db, site_id: int, user_id: int) -> WpSite:
    site = db.get(WpSite, site_id)
    if site is None or site.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="WP site not found"
        )
    return site


def _unset_other_defaults(db, user_id: int, except_id: int | None = None) -> None:
    q = db.query(WpSite).filter(WpSite.user_id == user_id, WpSite.is_default.is_(True))
    if except_id is not None:
        q = q.filter(WpSite.id != except_id)
    for other in q.all():
        other.is_default = False


@router.get("", response_model=list[WpSiteRead], summary="登録済み WP サイト一覧")
def list_sites(user: CurrentUser, db: DbSession) -> list[WpSiteRead]:
    rows = (
        db.query(WpSite)
        .filter(WpSite.user_id == user.id)
        .order_by(WpSite.is_default.desc(), WpSite.created_at.asc())
        .all()
    )
    return [_to_read(s) for s in rows]


@router.post(
    "",
    response_model=WpSiteRead,
    status_code=status.HTTP_201_CREATED,
    summary="WP サイトを登録 (最大 5)",
)
def create_site(
    payload: WpSiteCreate,
    user: CurrentUser,
    db: DbSession,
) -> WpSiteRead:
    count = db.query(WpSite).filter(WpSite.user_id == user.id).count()
    if count >= WP_SITE_MAX:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"WP site limit reached (max {WP_SITE_MAX})",
        )

    site = WpSite(
        user_id=user.id,
        name=payload.name,
        site_url=str(payload.site_url),
        username=payload.username,
        password_encrypted=encrypt_secret(payload.password),
        is_default=payload.is_default,
    )
    db.add(site)
    db.flush()  # id 確定
    if site.is_default:
        _unset_other_defaults(db, user.id, except_id=site.id)
    elif count == 0:
        # 最初の 1 件は自動で default に
        site.is_default = True
    db.commit()
    db.refresh(site)
    return _to_read(site)


@router.patch("/{site_id}", response_model=WpSiteRead, summary="WP サイトを更新")
def update_site(
    site_id: int,
    payload: WpSiteUpdate,
    user: CurrentUser,
    db: DbSession,
) -> WpSiteRead:
    site = _get_owned(db, site_id, user.id)
    data = payload.model_dump(exclude_unset=True)

    if "name" in data and data["name"] is not None:
        site.name = data["name"]
    if "site_url" in data and data["site_url"] is not None:
        site.site_url = str(data["site_url"])
    if "username" in data and data["username"] is not None:
        site.username = data["username"]
    if "password" in data and data["password"]:
        site.password_encrypted = encrypt_secret(data["password"])
    if "is_default" in data and data["is_default"] is True:
        _unset_other_defaults(db, user.id, except_id=site.id)
        site.is_default = True
    elif "is_default" in data and data["is_default"] is False:
        site.is_default = False

    db.commit()
    db.refresh(site)
    return _to_read(site)


@router.delete(
    "/{site_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="WP サイトを削除",
)
def delete_site(site_id: int, user: CurrentUser, db: DbSession) -> None:
    site = _get_owned(db, site_id, user.id)
    was_default = site.is_default
    db.delete(site)
    db.commit()
    if was_default:
        next_default = (
            db.query(WpSite)
            .filter(WpSite.user_id == user.id)
            .order_by(WpSite.created_at.asc())
            .first()
        )
        if next_default is not None:
            next_default.is_default = True
            db.commit()


@router.post("/{site_id}/verify", summary="登録済み資格情報で疎通確認")
def verify_site(site_id: int, user: CurrentUser, db: DbSession) -> dict:
    site = _get_owned(db, site_id, user.id)
    ok = wordpress_service.verify_credentials(
        site.site_url, site.username, decrypt_secret(site.password_encrypted)
    )
    return {"ok": ok}
