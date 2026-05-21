import csv
import io

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import func

from app.core.dependencies import CurrentAdmin, DbSession
from app.models import Article, Plan, User
from app.schemas import UserAdminUpdate, UserRead

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserRead], summary="ユーザー一覧 (管理者のみ)")
def list_users(
    _: CurrentAdmin,
    db: DbSession,
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> list[UserRead]:
    rows = (
        db.query(User)
        .order_by(User.created_at.desc())
        .limit(limit)
        .offset(offset)
        .all()
    )
    return [UserRead.model_validate(u) for u in rows]


@router.patch(
    "/users/{user_id}",
    response_model=UserRead,
    summary="ユーザーのプラン/状態を変更 (管理者のみ)",
)
def update_user(
    user_id: int,
    payload: UserAdminUpdate,
    admin: CurrentAdmin,
    db: DbSession,
) -> UserRead:
    target = db.get(User, user_id)
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")

    if target.id == admin.id and payload.is_admin is False:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admins cannot revoke their own admin flag",
        )

    data = payload.model_dump(exclude_unset=True)
    for key, value in data.items():
        if value is not None:
            setattr(target, key, value)
    db.commit()
    db.refresh(target)
    return UserRead.model_validate(target)


@router.get(
    "/articles/export/csv",
    summary="全ユーザーの記事を CSV エクスポート (管理者のみ)",
)
def admin_export_csv(_: CurrentAdmin, db: DbSession) -> StreamingResponse:
    rows = (
        db.query(Article, User.email)
        .join(User, User.id == Article.user_id)
        .order_by(Article.created_at.desc())
        .all()
    )
    buf = io.StringIO()
    writer = csv.writer(buf, quoting=csv.QUOTE_ALL)
    writer.writerow(
        [
            "id",
            "user_email",
            "title",
            "created_at",
            "status",
            "genre",
            "char_count",
            "wordpress_url",
            "content",
        ]
    )
    for a, email in rows:
        writer.writerow(
            [
                a.id,
                email or "",
                a.title or "",
                a.created_at.isoformat() if a.created_at else "",
                a.status.value if hasattr(a.status, "value") else (a.status or ""),
                a.genre or "",
                len(a.content or ""),
                a.wordpress_url or "",
                a.content or "",
            ]
        )
    data = "﻿" + buf.getvalue()
    return StreamingResponse(
        iter([data]),
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": 'attachment; filename="quickpost_articles_admin.csv"'
        },
    )


@router.get("/stats", summary="ざっくり統計 (管理者のみ)")
def get_stats(_: CurrentAdmin, db: DbSession) -> dict:
    total_users = db.query(func.count(User.id)).scalar() or 0
    total_articles = db.query(func.count(Article.id)).scalar() or 0

    by_plan_rows = (
        db.query(User.plan, func.count(User.id))
        .group_by(User.plan)
        .all()
    )
    by_plan = {p.value: 0 for p in Plan}
    for plan_value, count in by_plan_rows:
        # SQLAlchemy が enum を Plan インスタンスで返す場合と文字列で返す場合がある
        key = plan_value.value if hasattr(plan_value, "value") else plan_value
        by_plan[key] = count

    return {
        "total_users": total_users,
        "total_articles": total_articles,
        "users_by_plan": by_plan,
    }
