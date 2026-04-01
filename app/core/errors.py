from __future__ import annotations

from typing import Any, Optional


class AppError(Exception):
    def __init__(
        self,
        message: str,
        *,
        status_code: int = 400,
        code: str = "app_error",
        extra: Optional[dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.code = code
        self.extra = extra or {}


class NotFoundError(AppError):
    def __init__(self, message: str = "Resource not found.", *, code: str = "not_found") -> None:
        super().__init__(message, status_code=404, code=code)


class ValidationError(AppError):
    def __init__(self, message: str, *, code: str = "validation_error") -> None:
        super().__init__(message, status_code=422, code=code)


class ConfigurationError(AppError):
    def __init__(self, message: str, *, code: str = "configuration_error") -> None:
        super().__init__(message, status_code=500, code=code)
