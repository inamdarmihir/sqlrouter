from abc import ABC, abstractmethod


class BaseLLMService(ABC):
    @abstractmethod
    def generate_sql(self, question: str, schema_context: list[dict], business_rules: list[str]) -> str:
        raise NotImplementedError

    @abstractmethod
    def summarize(self, question: str, sql: str, row_count: int, columns: list[str], preview_rows: list[dict]) -> str:
        raise NotImplementedError
