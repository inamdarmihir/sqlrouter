from app.config import get_settings
from app.vector.base import BaseVectorStore


class SchemaStore:
    def __init__(self, vector_store: BaseVectorStore) -> None:
        self.vector_store = vector_store
        self.collection = get_settings().qdrant_collection_schema

    def upsert_chunks(self, chunks: list[dict]) -> None:
        self.vector_store.upsert(self.collection, chunks)

    def search(self, query_vector: list[float], top_k: int) -> list[dict]:
        return self.vector_store.search(self.collection, query_vector, limit=top_k)
