"""WordPress REST API 連携。Basic 認証 (アプリケーションパスワード推奨)。"""

import logging
import os

import httpx

from app.core.encryption import decrypt_secret

logger = logging.getLogger(__name__)


class WordPressError(RuntimeError):
    pass


class WordPressService:
    @staticmethod
    def publish_post(
        site_url: str,
        username: str,
        encrypted_password: str,
        title: str,
        content: str,
        status: str = "publish",
        featured_media_id: int | None = None,
    ) -> dict:
        """WordPress に新規投稿を作成し、{ id, link, status, ... } を返す。"""
        password = decrypt_secret(encrypted_password)
        api_url = site_url.rstrip("/") + "/wp-json/wp/v2/posts"

        payload: dict = {"title": title, "content": content, "status": status}
        if featured_media_id:
            payload["featured_media"] = featured_media_id

        try:
            with httpx.Client(timeout=30.0) as client:
                resp = client.post(api_url, json=payload, auth=(username, password))
        except httpx.HTTPError as e:
            logger.exception("WordPress request failed")
            raise WordPressError(f"WordPress request failed: {e}") from e

        if resp.status_code >= 400:
            logger.error("WordPress %s -> %s", api_url, resp.status_code)
            raise WordPressError(
                f"WordPress returned {resp.status_code}: {resp.text[:300]}"
            )

        return resp.json()

    @staticmethod
    def upload_media(
        site_url: str,
        username: str,
        encrypted_password: str,
        file_path: str,
        mime_type: str,
    ) -> int | None:
        """ローカル画像を WP メディアに登録し、返ってくる ID を返す。失敗時は None。"""
        if not os.path.exists(file_path):
            return None
        password = decrypt_secret(encrypted_password)
        api_url = site_url.rstrip("/") + "/wp-json/wp/v2/media"
        filename = os.path.basename(file_path)
        try:
            with open(file_path, "rb") as fh:
                data = fh.read()
            with httpx.Client(timeout=60.0) as client:
                resp = client.post(
                    api_url,
                    content=data,
                    auth=(username, password),
                    headers={
                        "Content-Type": mime_type,
                        "Content-Disposition": f'attachment; filename="{filename}"',
                    },
                )
        except (httpx.HTTPError, OSError):
            logger.exception("WordPress media upload failed")
            return None

        if resp.status_code >= 400:
            logger.error(
                "WordPress media upload %s -> %s : %s",
                api_url,
                resp.status_code,
                resp.text[:300],
            )
            return None

        try:
            return int(resp.json().get("id"))
        except (ValueError, TypeError):
            return None

    @staticmethod
    def verify_credentials(site_url: str, username: str, password: str) -> bool:
        """設定保存前の疎通確認用。/users/me で 200 が返れば OK。"""
        api_url = site_url.rstrip("/") + "/wp-json/wp/v2/users/me"
        try:
            with httpx.Client(timeout=15.0) as client:
                resp = client.get(api_url, auth=(username, password))
        except httpx.HTTPError:
            return False
        return resp.status_code == 200


wordpress_service = WordPressService()
