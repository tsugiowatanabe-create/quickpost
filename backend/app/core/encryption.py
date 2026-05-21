"""Fernet ベースの対称暗号ラッパ。WordPress パスワードなどの機密情報を DB に保存する前に通す。"""

from functools import lru_cache

from cryptography.fernet import Fernet, InvalidToken

from app.config import settings


@lru_cache
def _fernet() -> Fernet:
    key = settings.FERNET_KEY
    if not key:
        raise RuntimeError("FERNET_KEY is not configured")
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_secret(plain: str) -> str:
    """平文文字列を暗号化して保存可能な ASCII 文字列を返す。"""
    if plain is None:
        raise ValueError("plain must not be None")
    return _fernet().encrypt(plain.encode("utf-8")).decode("ascii")


def decrypt_secret(token: str) -> str:
    """encrypt_secret で暗号化した文字列を復号する。改ざん時は InvalidToken。"""
    return _fernet().decrypt(token.encode("ascii")).decode("utf-8")


__all__ = ["InvalidToken", "decrypt_secret", "encrypt_secret"]
