from fastapi import APIRouter

from app.agent.graph import get_graph
from app.models.requests import QueryRequest
from app.models.responses import QueryResponse

router = APIRouter(tags=['query'])


@router.post('/query', response_model=QueryResponse)
def query(payload: QueryRequest) -> QueryResponse:
    result = get_graph().run(payload.question, payload.thread_id)
    return QueryResponse(**result)
