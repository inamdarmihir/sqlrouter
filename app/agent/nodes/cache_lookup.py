from app.agent.state import AgentState
from app.embeddings.local import LocalEmbeddingService
from app.sql.table_extractor import tables_compatible
from app.utils.time import now_ts
from app.vector.query_cache_store import QueryCacheStore


def semantic_cache_lookup(state: AgentState, cache_store: QueryCacheStore) -> AgentState:
    if state.get('errors'):
        return state
    emb = LocalEmbeddingService()
    nl_vec = emb.embed_text(state.get('user_query', ''))
    sql_vec = emb.embed_text(state.get('normalized_sql', ''))
    candidates = cache_store.search_cache(nl_vec, sql_vec, top_k=8)
    for cand in candidates:
        payload = cand.get('payload', {})
        if payload.get('stale', True):
            continue
        if payload.get('query_type') != 'sql':
            continue
        deps = payload.get('table_dependencies', [])
        if not tables_compatible(state.get('table_dependencies', []), deps):
            continue
        state['cache_hit'] = True
        state['cache_id'] = cand['id']
        state['result_pointer'] = payload.get('result_pointer')
        cache_store.vector_store.update_payload(cache_store.collection, cand['id'], {
            'hit_count': int(payload.get('hit_count', 0)) + 1,
            'last_accessed': now_ts(),
        })
        return state
    state['cache_hit'] = False
    return state
