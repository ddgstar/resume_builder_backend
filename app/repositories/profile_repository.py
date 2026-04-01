from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile


class ProfileRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def list(self, *, offset: int, limit: int) -> tuple[list[Profile], int]:
        total = await self.session.scalar(select(func.count()).select_from(Profile))
        result = await self.session.scalars(
            select(Profile).order_by(Profile.updated_at.desc()).offset(offset).limit(limit)
        )
        return list(result.all()), int(total or 0)

    async def get(self, profile_id: str) -> Optional[Profile]:
        return await self.session.get(Profile, profile_id)

    async def create(self, profile: Profile) -> Profile:
        self.session.add(profile)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile

    async def save(self, profile: Profile) -> Profile:
        self.session.add(profile)
        await self.session.commit()
        await self.session.refresh(profile)
        return profile

    async def delete(self, profile: Profile) -> None:
        await self.session.delete(profile)
        await self.session.commit()
