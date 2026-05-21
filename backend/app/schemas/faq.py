from pydantic import BaseModel, Field


class FaqQuery(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class FaqAnswer(BaseModel):
    answer: str
    sources: list[str] = Field(default_factory=list)
