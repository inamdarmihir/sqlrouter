from typing import TypedDict


class AgentState(TypedDict, total=False):
    thread_id: str
    user_query: str
    intent: str | None
    schema_context: list[dict]
    generated_sql: str | None
    validated_sql: str | None
    normalized_sql: str | None
    table_dependencies: list[str]
    cache_hit: bool
    cache_id: str | None
    result_pointer: str | None
    dataframe_preview: list[dict] | None
    row_count: int | None
    columns: list[str]
    execution_ms: int | None
    result_summary: str | None
    final_answer: dict | None
    errors: list[str]
