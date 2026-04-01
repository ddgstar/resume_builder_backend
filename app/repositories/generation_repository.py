from __future__ import annotations

from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.generation import Generation


class GenerationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, generation: Generation) -> Generation:
        self.session.add(generation)
        await self.session.commit()
        await self.session.refresh(generation)
        return generation

    async def get(self, generation_id: str) -> Optional[Generation]:
        result = await self.session.scalars(
            select(Generation)
            .options(selectinload(Generation.profile))
            .where(Generation.id == generation_id)
        )
        return result.first()

    async def list(
        self,
        *,
        offset: int,
        limit: int,
        profile_id: Optional[str] = None,
    ) -> tuple[list[Generation], int]:
        count_stmt = select(func.count()).select_from(Generation)
        stmt = (
            select(Generation)
            .options(selectinload(Generation.profile))
            .order_by(Generation.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        if profile_id:
            count_stmt = count_stmt.where(Generation.profile_id == profile_id)
            stmt = stmt.where(Generation.profile_id == profile_id)
        total = await self.session.scalar(count_stmt)
        result = await self.session.scalars(stmt)
        return list(result.all()), int(total or 0)

    async def recent(self, *, limit: int = 5) -> list[Generation]:
        result = await self.session.scalars(
            select(Generation)
            .options(selectinload(Generation.profile))
            .order_by(Generation.created_at.desc())
            .limit(limit)
        )
        return list(result.all())

    async def recent_for_profile(self, *, profile_id: str, limit: int = 5) -> list[Generation]:
        result = await self.session.scalars(
            select(Generation)
            .options(selectinload(Generation.profile))
            .where(Generation.profile_id == profile_id)
            .order_by(Generation.created_at.desc())
            .limit(limit)
        )
        return list(result.all())

    async def count(self) -> int:
        total = await self.session.scalar(select(func.count()).select_from(Generation))
        return int(total or 0)

    async def count_for_profile(self, *, profile_id: str) -> int:
        total = await self.session.scalar(
            select(func.count()).select_from(Generation).where(Generation.profile_id == profile_id)
        )
        return int(total or 0)
