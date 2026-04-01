from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile
from app.repositories.generation_repository import GenerationRepository


class DashboardService:
    def __init__(self, session: AsyncSession, generation_repository: GenerationRepository) -> None:
        self.session = session
        self.generation_repository = generation_repository

    async def summary(self) -> dict[str, object]:
        profile_count = await self.session.scalar(select(func.count()).select_from(Profile))
        latest_profile = await self.session.scalar(select(Profile).order_by(Profile.updated_at.desc()).limit(1))
        recent_generations = await self.generation_repository.recent(limit=5)
        generation_count = await self.generation_repository.count()
        return {
            "profile_count": int(profile_count or 0),
            "generation_count": generation_count,
            "latest_profile": latest_profile,
            "recent_generations": recent_generations,
        }
