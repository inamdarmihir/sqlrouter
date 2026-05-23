from fastapi import APIRouter

from app.agent.graph import T2SQLGraph
from app.models.requests import QueryRequest
from app.models.responses import QueryResponse

router = APIRouter(tags=['query'])
_graph = T2SQLGraph()


@router.post('/query', response_model=QueryResponse)
def query(payload: QueryRequest) -> QueryResponse:
    result = _graph.run(payload.question, payload.thread_id)
    return QueryResponse(**result)
