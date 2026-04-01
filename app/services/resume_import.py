from __future__ import annotations

import io
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from app.core.errors import ValidationError

try:
    import docx2txt
except ImportError:  # pragma: no cover
    docx2txt = None

try:
    from pypdf import PdfReader
except ImportError:  # pragma: no cover
    PdfReader = None

try:
    from striprtf.striprtf import rtf_to_text
except ImportError:  # pragma: no cover
    rtf_to_text = None


SUPPORTED_EXTENSIONS = {".txt", ".md", ".docx", ".pdf", ".rtf"}


@dataclass
class ImportedResume:
    filename: str
    text: str
    size_bytes: int
    extension: str


class ResumeImportService:
    def __init__(self, *, max_upload_mb: int) -> None:
        self.max_upload_bytes = max_upload_mb * 1024 * 1024

    def import_resume(self, *, filename: Optional[str], content: bytes) -> ImportedResume:
        safe_filename = (filename or "resume.txt").strip() or "resume.txt"
        extension = Path(safe_filename).suffix.lower()
        if extension not in SUPPORTED_EXTENSIONS:
            raise ValidationError(
                f"Unsupported resume format '{extension or 'unknown'}'. Supported formats are: "
                f"{', '.join(sorted(SUPPORTED_EXTENSIONS))}."
            )
        if not content:
            raise ValidationError("Uploaded resume file is empty.")
        if len(content) > self.max_upload_bytes:
            raise ValidationError(
                f"Uploaded resume exceeds the {self.max_upload_bytes // (1024 * 1024)} MB limit."
            )

        text = self._extract_text(extension=extension, content=content)
        normalized = self._normalize_text(text)
        if len(normalized) < 30:
            raise ValidationError("Unable to extract enough resume content from the uploaded file.")

        return ImportedResume(
            filename=safe_filename,
            text=normalized,
            size_bytes=len(content),
            extension=extension,
        )

    def _extract_text(self, *, extension: str, content: bytes) -> str:
        if extension in {".txt", ".md"}:
            return content.decode("utf-8", errors="ignore")
        if extension == ".rtf":
            if rtf_to_text is None:
                raise ValidationError("RTF import is unavailable because striprtf is not installed.")
            return rtf_to_text(content.decode("utf-8", errors="ignore"))
        if extension == ".pdf":
            if PdfReader is None:
                raise ValidationError("PDF import is unavailable because pypdf is not installed.")
            reader = PdfReader(io.BytesIO(content))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        if extension == ".docx":
            if docx2txt is None:
                raise ValidationError("DOCX import is unavailable because docx2txt is not installed.")
            with tempfile.NamedTemporaryFile(suffix=".docx", delete=True) as handle:
                handle.write(content)
                handle.flush()
                return docx2txt.process(handle.name) or ""
        raise ValidationError("Unsupported resume format.")

    def _normalize_text(self, text: str) -> str:
        lines = [line.rstrip() for line in text.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
        collapsed: list[str] = []
        previous_blank = False
        for line in lines:
            stripped = line.strip()
            if not stripped:
                if previous_blank:
                    continue
                collapsed.append("")
                previous_blank = True
                continue
            collapsed.append(stripped)
            previous_blank = False
        return "\n".join(collapsed).strip()
