from fastapi import FastAPI

from app.api.routes_cache import router as cache_router
from app.api.routes_health import router as health_router
from app.api.routes_query import router as query_router
from app.api.routes_schema import router as schema_router
from app.config import get_settings
from app.utils.logging import configure_logging

configure_logging()
settings = get_settings()

app = FastAPI(title=settings.app_name, version='0.1.0')
app.include_router(health_router)
app.include_router(query_router)
app.include_router(schema_router)
app.include_router(cache_router)
