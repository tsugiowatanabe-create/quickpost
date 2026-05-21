from datetime import datetime

from pydantic import BaseModel, ConfigDict


EYECATCH_MAX_COUNT = 5
EYECATCH_MAX_BYTES = 2 * 1024 * 1024  # 1 枚 2 MB
EYECATCH_TOTAL_MAX_BYTES = 10 * 1024 * 1024  # 合計 10 MB


class EyecatchImageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_name: str
    mime_type: str
    byte_size: int
    created_at: datetime
    url: str
