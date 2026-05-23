from app.vector.query_cache_store import QueryCacheStore


class CacheInvalidationService:
    def __init__(self, cache_store: QueryCacheStore) -> None:
        self.cache_store = cache_store

    def invalidate_by_table(self, table_name: str) -> int:
        return self.cache_store.mark_stale_by_table(table_name)
