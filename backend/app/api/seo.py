from fastapi import APIRouter, HTTPException, Query, status

from app.core.dependencies import CurrentUser, DbSession
from app.models import SeoKeyword
from app.schemas import SeoKeywordCreate, SeoKeywordRead
from app.services.seo_service import seo_service

router = APIRouter(prefix="/seo", tags=["seo"])


@router.get("/keywords", response_model=list[SeoKeywordRead], summary="登録済みキーワード一覧")
def list_keywords(
    user: CurrentUser,
    db: DbSession,
    limit: int = Query(default=100, ge=1, le=500),
) -> list[SeoKeywordRead]:
    rows = (
        db.query(SeoKeyword)
        .filter(SeoKeyword.user_id == user.id)
        .order_by(SeoKeyword.created_at.desc())
        .limit(limit)
        .all()
    )
    return [SeoKeywordRead.model_validate(r) for r in rows]


@router.post(
    "/keywords",
    response_model=SeoKeywordRead,
    status_code=status.HTTP_201_CREATED,
    summary="キーワードを登録 (同じ keyword は upsert)",
)
def create_keyword(
    payload: SeoKeywordCreate,
    user: CurrentUser,
    db: DbSession,
) -> SeoKeywordRead:
    row = seo_service.upsert(
        db,
        user_id=user.id,
        keyword=payload.keyword,
        search_volume=payload.search_volume,
        difficulty=payload.difficulty,
    )
    db.commit()
    db.refresh(row)
    return SeoKeywordRead.model_validate(row)


@router.delete(
    "/keywords/{keyword_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="キーワード削除",
)
def delete_keyword(keyword_id: int, user: CurrentUser, db: DbSession) -> None:
    row = db.get(SeoKeyword, keyword_id)
    if row is None or row.user_id != user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Keyword not found")
    db.delete(row)
    db.commit()


@router.get("/suggest", summary="シード語から関連キーワードを Claude で提案")
def suggest_keywords(
    _: CurrentUser,
    seed: str = Query(min_length=1, max_length=255),
    limit: int = Query(default=10, ge=1, le=30),
) -> dict:
    try:
        items = seo_service.suggest(seed=seed, limit=limit)
    except RuntimeError as e:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=str(e))
    return {"seed": seed, "items": items}
