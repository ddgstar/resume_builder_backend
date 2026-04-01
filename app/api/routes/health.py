from fastapi import APIRouter, Depends

from app.api.dependencies import get_settings_dependency
from app.core.config import Settings

router = APIRouter(tags=["health"])


@router.get("/health")
async def health(settings: Settings = Depends(get_settings_dependency)) -> dict[str, str]:
    return {
        "status": "ok",
        "environment": settings.environment,
        "generation_provider": settings.generation_provider,
    }
