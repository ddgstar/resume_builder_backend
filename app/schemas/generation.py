from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, PageMeta


class GenerationCreate(BaseModel):
    profile_id: str
    job_description: str = Field(min_length=20)


class GenerationReadLight(ORMModel):
    id: str
    profile_id: str
    generated_summary: str
    top_keywords: str
    created_at: datetime


class GenerationRead(ORMModel):
    id: str
    profile_id: str
    job_description: str
    generated_resume: str
    generated_summary: str
    top_keywords: str
    created_at: datetime
    profile: Optional["ProfileRead"] = None


class GenerationListResponse(BaseModel):
    items: list[GenerationRead]
    page: PageMeta


class DashboardSummary(BaseModel):
    profile_count: int
    generation_count: int
    latest_profile: Optional["ProfileRead"]
    recent_generations: list[GenerationRead]


from app.schemas.profile import ProfileRead  # noqa: E402

GenerationRead.model_rebuild()
DashboardSummary.model_rebuild()
