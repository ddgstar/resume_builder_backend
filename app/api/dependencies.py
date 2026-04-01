from collections.abc import AsyncIterator

from fastapi import Depends, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings
from app.core.errors import ValidationError


def get_settings_dependency(request: Request) -> Settings:
    return request.app.state.settings


async def get_db_session(request: Request) -> AsyncIterator[AsyncSession]:
    session_manager = request.app.state.session_manager
    async for session in session_manager.session():
        yield session


def pagination_params(
    offset: int = 0,
    limit: int = 20,
    settings: Settings = Depends(get_settings_dependency),
) -> tuple[int, int]:
    if offset < 0:
        raise ValidationError("Offset must be 0 or greater.", code="invalid_offset")
    if limit <= 0:
        raise ValidationError("Limit must be greater than 0.", code="invalid_limit")
    return offset, min(limit, settings.max_page_size)
