from fastapi import APIRouter, Depends, File, Response, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import get_db_session, get_settings_dependency, pagination_params
from app.core.config import Settings
from app.repositories.generation_repository import GenerationRepository
from app.repositories.profile_repository import ProfileRepository
from app.schemas.common import PageMeta
from app.schemas.generation import GenerationReadLight
from app.schemas.profile import (
    ProfileCreate,
    ProfileListResponse,
    ProfileOverviewResponse,
    ProfileRead,
    ProfileResumeUploadResponse,
    ProfileUpdate,
)
from app.services.profile_service import ProfileService
from app.services.resume_import import ResumeImportService

router = APIRouter(prefix="/profiles", tags=["profiles"])


@router.get("", response_model=ProfileListResponse)
async def list_profiles(
    page: tuple[int, int] = Depends(pagination_params),
    session: AsyncSession = Depends(get_db_session),
) -> ProfileListResponse:
    offset, limit = page
    service = ProfileService(ProfileRepository(session))
    items, total = await service.list_profiles(offset=offset, limit=limit)
    return ProfileListResponse(
        items=[ProfileRead.model_validate(item) for item in items],
        page=PageMeta(total=total, offset=offset, limit=limit),
    )


@router.post("", response_model=ProfileRead, status_code=status.HTTP_201_CREATED)
async def create_profile(
    payload: ProfileCreate,
    session: AsyncSession = Depends(get_db_session),
) -> ProfileRead:
    service = ProfileService(ProfileRepository(session))
    profile = await service.create_profile(payload)
    return ProfileRead.model_validate(profile)


@router.get("/{profile_id}", response_model=ProfileRead)
async def get_profile(profile_id: str, session: AsyncSession = Depends(get_db_session)) -> ProfileRead:
    service = ProfileService(ProfileRepository(session))
    profile = await service.get_profile(profile_id)
    return ProfileRead.model_validate(profile)


@router.get("/{profile_id}/overview", response_model=ProfileOverviewResponse)
async def get_profile_overview(
    profile_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> ProfileOverviewResponse:
    profile_service = ProfileService(ProfileRepository(session))
    profile = await profile_service.get_profile(profile_id)
    generation_repository = GenerationRepository(session)
    generation_count = await generation_repository.count_for_profile(profile_id=profile_id)
    recent_generations = await generation_repository.recent_for_profile(profile_id=profile_id, limit=10)
    return ProfileOverviewResponse(
        profile=ProfileRead.model_validate(profile),
        generation_count=generation_count,
        recent_generations=[GenerationReadLight.model_validate(item) for item in recent_generations],
    )


@router.post("/{profile_id}/resume-upload", response_model=ProfileResumeUploadResponse)
async def upload_profile_resume(
    profile_id: str,
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings_dependency),
    session: AsyncSession = Depends(get_db_session),
) -> ProfileResumeUploadResponse:
    profile_service = ProfileService(ProfileRepository(session))
    await profile_service.get_profile(profile_id)
    content = await file.read()
    importer = ResumeImportService(max_upload_mb=settings.max_resume_upload_mb)
    imported = importer.import_resume(filename=file.filename, content=content)
    updated = await profile_service.update_profile(
        profile_id,
        ProfileUpdate(
            resume_text=imported.text,
            resume_original_filename=imported.filename,
        ),
    )
    return ProfileResumeUploadResponse(
        profile=ProfileRead.model_validate(updated),
        filename=imported.filename,
        extension=imported.extension,
        size_bytes=imported.size_bytes,
        extracted_characters=len(imported.text),
    )


@router.patch("/{profile_id}", response_model=ProfileRead)
async def update_profile(
    profile_id: str,
    payload: ProfileUpdate,
    session: AsyncSession = Depends(get_db_session),
) -> ProfileRead:
    service = ProfileService(ProfileRepository(session))
    profile = await service.update_profile(profile_id, payload)
    return ProfileRead.model_validate(profile)


@router.delete("/{profile_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_profile(profile_id: str, session: AsyncSession = Depends(get_db_session)) -> Response:
    service = ProfileService(ProfileRepository(session))
    await service.delete_profile(profile_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
