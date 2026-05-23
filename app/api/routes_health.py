from fastapi import APIRouter

from app.config import get_settings
from app.models.responses import HealthResponse

router = APIRouter(tags=['health'])


@router.get('/health', response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status='ok',
        sqlserver='ok' if settings.sqlserver_mock_mode else 'error',
        qdrant='ok',
        embedding_model=settings.embedding_model,
    )
