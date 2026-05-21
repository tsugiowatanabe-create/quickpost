import os

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.dependencies import CurrentUser, DbSession
from app.models import EyecatchImage
from app.schemas import EyecatchImageRead
from app.schemas.eyecatch_image import (
    EYECATCH_MAX_BYTES,
    EYECATCH_MAX_COUNT,
    EYECATCH_TOTAL_MAX_BYTES,
)
from app.services import eyecatch_service

router = APIRouter(prefix="/eyecatch", tags=["eyecatch"])


def _to_read(img: EyecatchImage) -> EyecatchImageRead:
    return EyecatchImageRead(
        id=img.id,
        original_name=img.original_name,
        mime_type=img.mime_type,
        byte_size=img.byte_size,
        created_at=img.created_at,
        url=eyecatch_service.public_url(img.user_id, img.stored_name),
    )


@router.get(
    "",
    response_model=list[EyecatchImageRead],
    summary="アイキャッチ候補画像一覧",
)
def list_images(user: CurrentUser, db: DbSession) -> list[EyecatchImageRead]:
    rows = (
        db.query(EyecatchImage)
        .filter(EyecatchImage.user_id == user.id)
        .order_by(EyecatchImage.created_at.desc())
        .all()
    )
    return [_to_read(r) for r in rows]


@router.post(
    "",
    response_model=EyecatchImageRead,
    status_code=status.HTTP_201_CREATED,
    summary="アイキャッチ候補画像をアップロード",
)
async def upload_image(
    user: CurrentUser,
    db: DbSession,
    file: UploadFile = File(...),
) -> EyecatchImageRead:
    mime = (file.content_type or "").lower()
    if mime not in eyecatch_service.ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image type (jpeg/png/webp/gif のみ)",
        )

    rows = (
        db.query(EyecatchImage).filter(EyecatchImage.user_id == user.id).all()
    )
    if len(rows) >= EYECATCH_MAX_COUNT:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"画像は最大 {EYECATCH_MAX_COUNT} 枚までです",
        )

    data = await file.read()
    if len(data) > EYECATCH_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="1 枚あたり 2MB 以下にしてください",
        )
    total = sum(r.byte_size for r in rows) + len(data)
    if total > EYECATCH_TOTAL_MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="合計 10MB を超えています",
        )

    eyecatch_service.ensure_user_dir(user.id)
    stored = eyecatch_service.make_stored_name(mime)
    path = eyecatch_service.stored_path(user.id, stored)
    with open(path, "wb") as fh:
        fh.write(data)

    img = EyecatchImage(
        user_id=user.id,
        stored_name=stored,
        original_name=file.filename or "uploaded",
        mime_type=mime,
        byte_size=len(data),
    )
    db.add(img)
    db.commit()
    db.refresh(img)
    return _to_read(img)


@router.delete(
    "/{image_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="アイキャッチ画像を削除",
)
def delete_image(image_id: int, user: CurrentUser, db: DbSession) -> None:
    img = db.get(EyecatchImage, image_id)
    if img is None or img.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Image not found"
        )
    path = eyecatch_service.stored_path(img.user_id, img.stored_name)
    try:
        if os.path.exists(path):
            os.remove(path)
    except OSError:
        pass
    db.delete(img)
    db.commit()
