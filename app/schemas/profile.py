from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel, PageMeta
from app.schemas.generation import GenerationReadLight


DEFAULT_BASE_PROMPT = """You are tailoring an existing resume for a specific job description.

Keep the candidate fully truthful to the supplied base resume.
Preserve the resume's structure, chronology, education, and overall formatting style.
Only tailor the professional summary, skills, and experience bullet points where it improves alignment.
Do not invent employers, titles, dates, degrees, certifications, or accomplishments.
"""


class ProfileBase(BaseModel):
    name: str = Field(default="", max_length=200)
    location: str = Field(default="", max_length=200)
    email: str = Field(default="", max_length=255)
    phone_number: str = Field(default="", max_length=100)
    linkedin_url: str = Field(default="", max_length=500)
    base_prompt: str = Field(default=DEFAULT_BASE_PROMPT)
    resume_text: str = Field(default="")
    resume_original_filename: Optional[str] = Field(default=None, max_length=255)


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=200)
    location: Optional[str] = Field(default=None, max_length=200)
    email: Optional[str] = Field(default=None, max_length=255)
    phone_number: Optional[str] = Field(default=None, max_length=100)
    linkedin_url: Optional[str] = Field(default=None, max_length=500)
    base_prompt: Optional[str] = None
    resume_text: Optional[str] = None
    resume_original_filename: Optional[str] = Field(default=None, max_length=255)


class ProfileRead(ORMModel, ProfileBase):
    id: str
    created_at: datetime
    updated_at: datetime


class ProfileListResponse(BaseModel):
    items: list[ProfileRead]
    page: PageMeta


class ProfileResumeUploadResponse(BaseModel):
    profile: ProfileRead
    filename: str
    extension: str
    size_bytes: int
    extracted_characters: int


class ProfileOverviewResponse(BaseModel):
    profile: ProfileRead
    generation_count: int
    recent_generations: list[GenerationReadLight]
