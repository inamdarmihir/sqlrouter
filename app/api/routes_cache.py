from fastapi import APIRouter

from app.agent.graph import T2SQLGraph
from app.cache.invalidation import CacheInvalidationService
from app.models.requests import CacheInvalidateRequest

router = APIRouter(tags=['cache'])
_graph = T2SQLGraph()
_invalidator = CacheInvalidationService(_graph.cache_store)


@router.post('/cache/invalidate')
def invalidate(payload: CacheInvalidateRequest) -> dict:
    count = _invalidator.invalidate_by_table(payload.table_name)
    return {'table_name': payload.table_name, 'invalidated_count': count}


@router.post('/cache/purge')
def purge() -> dict:
    purged = _graph.cache_store.purge_stale()
    return {'purged_count': purged}


@router.get('/cache/stats')
def stats() -> dict:
    return _graph.cache_store.stats()
