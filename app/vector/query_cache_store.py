from collections import defaultdict
from app.config import get_settings
from app.vector.base import BaseVectorStore


class QueryCacheStore:
    def __init__(self, vector_store: BaseVectorStore) -> None:
        self.vector_store = vector_store
        self.collection = get_settings().qdrant_collection_cache

    def upsert_entry(self, point: dict) -> None:
        self.vector_store.upsert(self.collection, [point])

    def search_cache(self, query_nl_vec: list[float], query_sql_vec: list[float], top_k: int = 10) -> list[dict]:
        settings = get_settings()
        nl = self.vector_store.search(self.collection, query_nl_vec, limit=top_k, filters={'stale': False, 'query_type': 'sql'}, vector_name='query_nl')
        sql = self.vector_store.search(self.collection, query_sql_vec, limit=top_k, filters={'stale': False, 'query_type': 'sql'}, vector_name='query_sql')
        merged: dict[str, dict] = defaultdict(dict)
        for c in nl:
            merged[c['id']]['nl_score'] = c['score']
            merged[c['id']]['payload'] = c.get('payload', {})
        for c in sql:
            merged[c['id']]['sql_score'] = c['score']
            merged[c['id']]['payload'] = c.get('payload', {})
        out = []
        for pid, item in merged.items():
            final = 0.6 * item.get('nl_score', 0.0) + 0.4 * item.get('sql_score', 0.0)
            if final >= settings.sql_cache_threshold:
                out.append({'id': pid, 'score': final, 'payload': item.get('payload', {})})
        return sorted(out, key=lambda x: x['score'], reverse=True)

    def mark_stale_by_table(self, table_name: str) -> int:
        points = self.vector_store.scroll(self.collection, limit=10000)
        count = 0
        for p in points:
            deps = p.get('payload', {}).get('table_dependencies', [])
            if table_name in deps and not p.get('payload', {}).get('stale', False):
                self.vector_store.update_payload(self.collection, p['id'], {'stale': True})
                count += 1
        return count

    def purge_stale(self) -> int:
        points = self.vector_store.scroll(self.collection, filters={'stale': True}, limit=10000)
        ids = [p['id'] for p in points]
        if not ids:
            return 0
        return self.vector_store.delete(self.collection, ids)

    def stats(self) -> dict:
        points = self.vector_store.scroll(self.collection, limit=10000)
        stale = [p for p in points if p.get('payload', {}).get('stale', False)]
        active = [p for p in points if not p.get('payload', {}).get('stale', False)]
        table_count: dict[str, int] = {}
        for p in points:
            for t in p.get('payload', {}).get('table_dependencies', []):
                table_count[t] = table_count.get(t, 0) + 1
        top_tables = sorted(table_count.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            'total_entries': len(points),
            'active_entries': len(active),
            'stale_entries': len(stale),
            'top_tables': [{'table': t, 'count': c} for t, c in top_tables],
        }
