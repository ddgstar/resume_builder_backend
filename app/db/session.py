from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import Settings
from app.db.base import Base


class SessionManager:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._ensure_sqlite_parent_dir(settings.database_url)
        self.engine: AsyncEngine = create_async_engine(settings.database_url, future=True)
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False, class_=AsyncSession)

    async def init_models(self) -> None:
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        await self.engine.dispose()

    async def session(self) -> AsyncIterator[AsyncSession]:
        async with self.session_factory() as session:
            yield session

    @staticmethod
    def _ensure_sqlite_parent_dir(database_url: str) -> None:
        sqlite_prefix = "sqlite+aiosqlite:///"
        if not database_url.startswith(sqlite_prefix):
            return
        raw_path = database_url.removeprefix(sqlite_prefix)
        if raw_path == ":memory:":
            return
        db_path = Path(raw_path)
        if not db_path.is_absolute():
            db_path = Path.cwd() / db_path
        db_path.parent.mkdir(parents=True, exist_ok=True)
