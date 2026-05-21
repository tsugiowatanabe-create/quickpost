"""SEO 関連のロジック。キーワード CRUD はそのまま DB だが、提案は Claude を経由する。"""

from sqlalchemy.orm import Session

from app.models import SeoKeyword
from app.services.claude_service import claude_service


class SeoService:
    @staticmethod
    def suggest(seed: str, limit: int = 10) -> list[dict]:
        return claude_service.suggest_seo_keywords(seed, limit=limit)

    @staticmethod
    def upsert(db: Session, user_id: int, keyword: str,
               search_volume: int | None, difficulty: float | None) -> SeoKeyword:
        existing = (
            db.query(SeoKeyword)
            .filter(SeoKeyword.user_id == user_id, SeoKeyword.keyword == keyword)
            .first()
        )
        if existing is not None:
            if search_volume is not None:
                existing.search_volume = search_volume
            if difficulty is not None:
                existing.difficulty = difficulty
            return existing

        row = SeoKeyword(
            user_id=user_id,
            keyword=keyword,
            search_volume=search_volume,
            difficulty=difficulty,
        )
        db.add(row)
        return row


seo_service = SeoService()
