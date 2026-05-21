from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class SeoKeywordCreate(BaseModel):
    keyword: str = Field(min_length=1, max_length=255)
    search_volume: int | None = Field(default=None, ge=0)
    difficulty: float | None = Field(default=None, ge=0.0, le=100.0)


class SeoKeywordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    keyword: str
    search_volume: int | None
    difficulty: float | None
    last_used_at: datetime | None
    created_at: datetime
