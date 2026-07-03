import pandas as pd

from app.agent.state import AgentState
from app.cache.result_store import ResultStore
from app.embeddings.local import LocalEmbeddingService
from app.utils.ids import new_point_id
from app.utils.time import now_ts
from app.vector.query_cache_store import QueryCacheStore


def cache_write(state: AgentState, cache_store: QueryCacheStore, result_store: ResultStore) -> AgentState:
    if state.get('errors') or state.get('cache_hit'):
        return state
    cache_id = new_point_id()
    df = pd.DataFrame(state.get('dataframe_preview') or [])
    pointer = result_store.save(cache_id, df)
    emb = LocalEmbeddingService()
    point = {
        'id': cache_id,
        'vector': {
            'query_nl': emb.embed_text(state.get('user_query', '')),
            'query_sql': emb.embed_text(state.get('normalized_sql', '')),
            'result_summary': emb.embed_text(state.get('result_summary', '')),
        },
        'payload': {
            'query_type': 'sql',
            'source': 'sqlserver',
            'query_nl_text': state.get('user_query', ''),
            'query_sql_text': state.get('validated_sql', ''),
            'normalized_sql_text': state.get('normalized_sql', ''),
            'table_dependencies': state.get('table_dependencies', []),
            'fetched_at': now_ts(),
            'hit_count': 0,
            'last_accessed': now_ts(),
            'result_pointer': pointer,
            'result_row_count': state.get('row_count', 0),
            'stale': False,
            'execution_ms': state.get('execution_ms', 0),
            'user_safe_summary': state.get('result_summary', ''),
        },
    }
    cache_store.upsert_entry(point)
    state['cache_id'] = cache_id
    state['result_pointer'] = pointer
    return state
