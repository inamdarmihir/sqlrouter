from abc import ABC, abstractmethod
from typing import Any


class BaseVectorStore(ABC):
    @abstractmethod
    def ensure_collection(self, name: str, vector_size: int, named_vectors: dict[str, int] | None = None) -> None:
        raise NotImplementedError

    @abstractmethod
    def upsert(self, collection: str, points: list[dict[str, Any]]) -> None:
        raise NotImplementedError

    @abstractmethod
    def search(self, collection: str, vector: list[float], limit: int, filters: dict[str, Any] | None = None, vector_name: str | None = None) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def scroll(self, collection: str, filters: dict[str, Any] | None = None, limit: int = 100) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def update_payload(self, collection: str, point_id: str, payload: dict[str, Any]) -> None:
        raise NotImplementedError

    @abstractmethod
    def delete(self, collection: str, point_ids: list[str]) -> int:
        raise NotImplementedError
