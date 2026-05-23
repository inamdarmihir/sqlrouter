from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    sqlserver: str
    qdrant: str
    embedding_model: str
    version: str = '0.1.0'


class QueryResponse(BaseModel):
    thread_id: str
    answer: str
    sql: str | None
    cache_hit: bool
    cache_id: str | None
    row_count: int | None
    preview: list[dict]
    summary: str | None
    errors: list[str]
