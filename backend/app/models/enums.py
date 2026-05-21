import enum


class Plan(str, enum.Enum):
    FREE = "free"
    STANDARD = "standard"
    PRO = "pro"


class ArticleStatus(str, enum.Enum):
    DRAFT = "draft"
    GENERATED = "generated"
    PUBLISHED = "published"
    FAILED = "failed"


PLAN_LIMITS = {
    Plan.FREE: {"monthly_articles": 5, "retention_days": 30},
    Plan.STANDARD: {"monthly_articles": 50, "retention_days": 90},
    Plan.PRO: {"monthly_articles": 200, "retention_days": None},
}

# 初回 30 日間のトライアル上限。Pro と同じ全機能・保存無制限だが、
# 月の記事生成本数のみ 20 本に制限する。
TRIAL_MONTHLY_ARTICLES = 20
