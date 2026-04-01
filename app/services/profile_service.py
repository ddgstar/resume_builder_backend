from __future__ import annotations

from app.core.errors import NotFoundError
from app.models.profile import Profile
from app.repositories.profile_repository import ProfileRepository
from app.schemas.profile import ProfileCreate, ProfileUpdate


class ProfileService:
    def __init__(self, repository: ProfileRepository) -> None:
        self.repository = repository

    async def list_profiles(self, *, offset: int, limit: int) -> tuple[list[Profile], int]:
        return await self.repository.list(offset=offset, limit=limit)

    async def get_profile(self, profile_id: str) -> Profile:
        profile = await self.repository.get(profile_id)
        if profile is None:
            raise NotFoundError("Profile not found.", code="profile_not_found")
        return profile

    async def create_profile(self, payload: ProfileCreate) -> Profile:
        profile = Profile(**payload.model_dump())
        return await self.repository.create(profile)

    async def update_profile(self, profile_id: str, payload: ProfileUpdate) -> Profile:
        profile = await self.get_profile(profile_id)
        for field, value in payload.model_dump(exclude_unset=True).items():
            setattr(profile, field, value)
        return await self.repository.save(profile)

    async def delete_profile(self, profile_id: str) -> None:
        profile = await self.get_profile(profile_id)
        await self.repository.delete(profile)
