from fastapi import APIRouter

from app.agent.graph import get_graph
from app.cache.invalidation import CacheInvalidationService
from app.models.requests import CacheInvalidateRequest

router = APIRouter(tags=['cache'])


@router.post('/cache/invalidate')
def invalidate(payload: CacheInvalidateRequest) -> dict:
    graph = get_graph()
    count = CacheInvalidationService(graph.cache_store).invalidate_by_table(payload.table_name)
    return {'table_name': payload.table_name, 'invalidated_count': count}


@router.post('/cache/purge')
def purge() -> dict:
    purged = get_graph().cache_store.purge_stale()
    return {'purged_count': purged}


@router.get('/cache/stats')
def stats() -> dict:
    return get_graph().cache_store.stats()
