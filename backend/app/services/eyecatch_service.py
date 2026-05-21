"""アイキャッチ画像の保存先パス管理 & ランダム選択。"""

import os
import random
import secrets

from app.config import settings as app_settings
from app.models import EyecatchImage


ALLOWED_MIME = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


def user_dir(user_id: int) -> str:
    return os.path.join(app_settings.UPLOAD_DIR, str(user_id))


def ensure_user_dir(user_id: int) -> str:
    path = user_dir(user_id)
    os.makedirs(path, exist_ok=True)
    return path


def stored_path(user_id: int, stored_name: str) -> str:
    return os.path.join(user_dir(user_id), stored_name)


def make_stored_name(mime_type: str) -> str:
    ext = ALLOWED_MIME.get(mime_type, "")
    return secrets.token_hex(16) + ext


def pick_random(images: list[EyecatchImage]) -> EyecatchImage | None:
    if not images:
        return None
    return random.choice(images)


def public_url(user_id: int, stored_name: str) -> str:
    return f"/uploads/{user_id}/{stored_name}"
