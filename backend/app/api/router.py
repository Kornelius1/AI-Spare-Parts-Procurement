from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.analyses import router as analyses_router
from app.api.v1.quotations import router as quotations_router
from app.api.v1.recommendations import router as recommendations_router


api_router = APIRouter()

api_router.include_router(
    health_router,
)

api_router.include_router(
    analyses_router,
)

api_router.include_router(
    quotations_router,
)

api_router.include_router(
    recommendations_router,
)