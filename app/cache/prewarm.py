from app.cache.result_store import ResultStore
from app.db.sqlserver import SQLServerClient
from app.utils.time import now_ts
from app.vector.query_cache_store import QueryCacheStore


class CachePrewarmService:
    def __init__(self, cache_store: QueryCacheStore, sql_client: SQLServerClient, result_store: ResultStore) -> None:
        self.cache_store = cache_store
        self.sql_client = sql_client
        self.result_store = result_store

    def prewarm(self, min_hits: int = 5) -> int:
        points = self.cache_store.vector_store.scroll(self.cache_store.collection, limit=10000)
        refreshed = 0
        for p in points:
            payload = p.get('payload', {})
            if payload.get('stale') or payload.get('hit_count', 0) < min_hits:
                continue
            sql = payload.get('query_sql_text')
            if not sql:
                continue
            result = self.sql_client.execute_select(sql)
            pointer = self.result_store.save(p['id'], result.dataframe)
            self.cache_store.vector_store.update_payload(self.cache_store.collection, p['id'], {
                'result_pointer': pointer,
                'fetched_at': now_ts(),
                'stale': False,
            })
            refreshed += 1
        return refreshed
