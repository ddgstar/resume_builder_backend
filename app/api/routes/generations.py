from typing import Optional

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session, get_settings_dependency, pagination_params
from app.core.config import Settings
from app.repositories.generation_repository import GenerationRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.common import PageMeta
from app.schemas.generation import GenerationCreate, GenerationListResponse, GenerationRead
from app.services.profile_service import ProfileService
from app.services.resume_generator import ResumeGenerationService

router = APIRouter(prefix="/generations", tags=["generations"])


@router.get("", response_model=GenerationListResponse)
async def list_generations(
    profile_id: Optional[str] = None,
    page: tuple[int, int] = Depends(pagination_params),
    session: AsyncSession = Depends(get_db_session),
) -> GenerationListResponse:
    offset, limit = page
    repository = GenerationRepository(session)
    items, total = await repository.list(offset=offset, limit=limit, profile_id=profile_id)
    return GenerationListResponse(
        items=[GenerationRead.model_validate(item) for item in items],
        page=PageMeta(total=total, offset=offset, limit=limit),
    )


@router.post("", response_model=GenerationRead, status_code=201)
async def create_generation(
    payload: GenerationCreate,
    settings: Settings = Depends(get_settings_dependency),
    session: AsyncSession = Depends(get_db_session),
) -> GenerationRead:
    profile_service = ProfileService(ProfileRepository(session))
    profile = await profile_service.get_profile(payload.profile_id)
    service = ResumeGenerationService(GenerationRepository(session), settings)
    generation = await service.create_generation(profile=profile, job_description=payload.job_description)
    generation = await GenerationRepository(session).get(generation.id) or generation
    return GenerationRead.model_validate(generation)


@router.get("/{generation_id}", response_model=GenerationRead)
async def get_generation(generation_id: str, session: AsyncSession = Depends(get_db_session)) -> GenerationRead:
    generation = await GenerationRepository(session).get(generation_id)
    if generation is None:
        from app.core.errors import NotFoundError

        raise NotFoundError("Generation not found.", code="generation_not_found")
    return GenerationRead.model_validate(generation)
