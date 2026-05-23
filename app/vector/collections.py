from app.config import get_settings
from app.vector.qdrant_client import QdrantVectorStore


def ensure_default_collections(store: QdrantVectorStore) -> None:
    settings = get_settings()
    store.ensure_collection(settings.qdrant_collection_schema, settings.embedding_dim)
    store.ensure_collection(
        settings.qdrant_collection_cache,
        settings.embedding_dim,
        named_vectors={
            'query_nl': settings.embedding_dim,
            'query_sql': settings.embedding_dim,
            'result_summary': settings.embedding_dim,
        },
    )
