from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl


WP_SITE_MAX = 5


class WpSiteCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    site_url: HttpUrl
    username: str = Field(min_length=1, max_length=255)
    password: str = Field(min_length=1, max_length=255, description="平文 / 保存時に暗号化")
    is_default: bool = False


class WpSiteUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    site_url: HttpUrl | None = None
    username: str | None = Field(default=None, min_length=1, max_length=255)
    password: str | None = Field(default=None, max_length=255)
    is_default: bool | None = None


class WpSiteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    site_url: str
    username: str
    is_default: bool
    created_at: datetime
    updated_at: datetime
