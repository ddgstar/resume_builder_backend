from functools import lru_cache
from typing import Optional

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AutoResumeBuilder Web API"
    environment: str = "development"
    api_prefix: str = "/api"
    database_url: str = "sqlite+aiosqlite:///./data/autoresumebuilder.db"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://127.0.0.1:5173", "http://localhost:5173"])
    max_page_size: int = 100
    default_page_size: int = 20
    generation_provider: str = "auto"
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-5"
    max_resume_upload_mb: int = 8

    model_config = SettingsConfigDict(env_prefix="ARB_", env_file=".env", extra="ignore")


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
