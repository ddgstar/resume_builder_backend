from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session
from app.repositories.generation_repository import GenerationRepository
from app.schemas.generation import DashboardSummary, GenerationRead
from app.schemas.profile import ProfileRead
from app.services.dashboard_service import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/summary", response_model=DashboardSummary)
async def dashboard_summary(session: AsyncSession = Depends(get_db_session)) -> DashboardSummary:
    service = DashboardService(session, GenerationRepository(session))
    summary = await service.summary()
    latest_profile = summary["latest_profile"]
    recent_generations = summary["recent_generations"]
    return DashboardSummary(
        profile_count=summary["profile_count"],
        generation_count=summary["generation_count"],
        latest_profile=ProfileRead.model_validate(latest_profile) if latest_profile else None,
        recent_generations=[GenerationRead.model_validate(item) for item in recent_generations],
    )
