from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.scheduled_article import ScheduleStatus


class ScheduledArticleCreate(BaseModel):
    """カレンダーから予約作成。

    既存記事を予約する場合は article_id を指定、生成も予約する場合は topic を指定。
    どちらか必須。
    """

    article_id: int | None = None
    wp_site_id: int | None = None
    topic: str = Field(default="", max_length=500)
    title: str | None = Field(default=None, max_length=500)
    scheduled_at: datetime


class ScheduledArticleUpdate(BaseModel):
    wp_site_id: int | None = None
    topic: str | None = Field(default=None, max_length=500)
    title: str | None = Field(default=None, max_length=500)
    scheduled_at: datetime | None = None
    status: ScheduleStatus | None = None


class ScheduledArticleRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    article_id: int | None
    wp_site_id: int | None
    wp_site_name: str | None = None
    topic: str
    title: str | None
    scheduled_at: datetime
    status: ScheduleStatus
    last_error: str | None
    created_at: datetime
    updated_at: datetime
