from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(min_length=1)
    thread_id: str | None = None


class CacheInvalidateRequest(BaseModel):
    table_name: str = Field(min_length=1)
