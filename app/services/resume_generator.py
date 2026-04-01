from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from textwrap import shorten
from typing import Optional, Protocol

from app.core.config import Settings
from app.core.errors import ConfigurationError, ValidationError
from app.models.generation import Generation
from app.models.profile import Profile
from app.repositories.generation_repository import GenerationRepository

try:
    from openai import AsyncOpenAI
except ImportError:  # pragma: no cover
    AsyncOpenAI = None

logger = logging.getLogger(__name__)

COMMON_KEYWORDS = [
    "python", "java", "javascript", "typescript", "react", "node", "fastapi", "django", "flask",
    "aws", "azure", "gcp", "docker", "kubernetes", "terraform", "postgresql", "mysql", "redis",
    "graphql", "rest", "microservices", "ci/cd", "git", "linux", "spark", "airflow", "pandas",
    "machine learning", "data engineering", "backend", "frontend", "full stack", "system design",
]

SECTION_PATTERNS = {
    "summary": ["summary", "professional summary", "profile"],
    "skills": ["skills", "technical skills", "core competencies"],
}


@dataclass
class GeneratedResume:
    summary: str
    top_keywords: list[str]
    body: str


class ResumeProvider(Protocol):
    async def generate(self, *, profile: Profile, job_description: str) -> GeneratedResume:
        ...


class HeuristicResumeGenerator:
    async def generate(self, *, profile: Profile, job_description: str) -> GeneratedResume:
        base_resume = profile.resume_text.strip()
        if not base_resume:
            raise ValidationError("Profile is missing a base resume.")

        matched_keywords = self._matched_keywords(job_description=job_description, resume_text=base_resume)
        summary = self._generate_summary(profile=profile, job_description=job_description, matched_keywords=matched_keywords)
        body = self._merge_resume(base_resume=base_resume, summary=summary, matched_keywords=matched_keywords)
        return GeneratedResume(summary=summary, top_keywords=matched_keywords, body=body)

    def _matched_keywords(self, *, job_description: str, resume_text: str) -> list[str]:
        jd_lower = job_description.lower()
        resume_lower = resume_text.lower()
        matches = [keyword for keyword in COMMON_KEYWORDS if keyword in jd_lower and keyword in resume_lower]
        if matches:
            return matches[:8]

        tokens = re.findall(r"[A-Za-z][A-Za-z+.#/-]{2,}", job_description)
        seen: list[str] = []
        for token in tokens:
            normalized = token.lower()
            if normalized in resume_lower and normalized not in seen:
                seen.append(normalized)
            if len(seen) == 8:
                break
        return seen

    def _generate_summary(self, *, profile: Profile, job_description: str, matched_keywords: list[str]) -> str:
        headline = shorten(" ".join(job_description.split()), width=160, placeholder="...")
        keyword_phrase = ", ".join(matched_keywords[:4]) if matched_keywords else "delivery, collaboration, and execution"
        return (
            f"{profile.name or 'This candidate'} is a strong match for the opportunity based on proven experience in "
            f"{keyword_phrase}. The resume is tailored against the supplied job description while staying grounded in the "
            f"candidate's original background. Target role context: {headline}"
        )

    def _merge_resume(self, *, base_resume: str, summary: str, matched_keywords: list[str]) -> str:
        lines = base_resume.splitlines()
        if not lines:
            return summary

        lines = self._replace_section(lines=lines, section_name="summary", replacement=[summary])
        if matched_keywords:
            skill_line = " | ".join(keyword.title() for keyword in matched_keywords)
            lines = self._replace_section(
                lines=lines,
                section_name="skills",
                replacement=[skill_line],
                fallback_heading="SKILLS",
            )
        return "\n".join(lines).strip()

    def _replace_section(
        self,
        *,
        lines: list[str],
        section_name: str,
        replacement: list[str],
        fallback_heading: Optional[str] = None,
    ) -> list[str]:
        patterns = SECTION_PATTERNS[section_name]
        heading_index = self._find_heading_index(lines, patterns)
        if heading_index is None:
            if fallback_heading is None:
                return [*replacement, "", *lines]
            return [*lines, "", fallback_heading, *replacement]

        start = heading_index + 1
        end = start
        while end < len(lines):
            candidate = lines[end].strip().lower()
            if candidate and candidate in {name for values in SECTION_PATTERNS.values() for name in values}:
                break
            if candidate.isupper() and len(candidate.split()) <= 4 and end != start:
                break
            end += 1

        return [*lines[:start], *replacement, *lines[end:]]

    def _find_heading_index(self, lines: list[str], patterns: list[str]) -> Optional[int]:
        normalized_patterns = {pattern.lower() for pattern in patterns}
        for index, line in enumerate(lines):
            normalized = line.strip().lower().rstrip(":")
            if normalized in normalized_patterns:
                return index
        return None


class OpenAIResumeGenerator:
    def __init__(self, *, settings: Settings, fallback: Optional[HeuristicResumeGenerator] = None) -> None:
        if AsyncOpenAI is None:
            raise ConfigurationError("The OpenAI SDK is not installed.")
        if not settings.openai_api_key:
            raise ConfigurationError("ARB_OPENAI_API_KEY is not configured.")
        self.settings = settings
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.fallback = fallback or HeuristicResumeGenerator()

    async def generate(self, *, profile: Profile, job_description: str) -> GeneratedResume:
        base_resume = profile.resume_text.strip()
        if not base_resume:
            raise ValidationError("Profile is missing a base resume.")

        heuristic = await self.fallback.generate(profile=profile, job_description=job_description)
        prompt = self._build_prompt(profile=profile, job_description=job_description, heuristic=heuristic)
        response = await self.client.responses.create(
            model=self.settings.openai_model,
            input=prompt,
        )
        output_text = (response.output_text or "").strip()
        if not output_text:
            logger.warning("OpenAI resume generation returned empty output. Falling back to heuristic generation.")
            return heuristic
        return GeneratedResume(
            summary=heuristic.summary,
            top_keywords=heuristic.top_keywords,
            body=output_text,
        )

    def _build_prompt(self, *, profile: Profile, job_description: str, heuristic: GeneratedResume) -> str:
        base_prompt = (profile.base_prompt or "").strip()
        return (
            "You are tailoring a professional resume for a specific job description.\n\n"
            "Rules:\n"
            "- Keep the candidate completely truthful to the base resume.\n"
            "- Preserve chronology and core facts.\n"
            "- Do not invent employers, titles, dates, degrees, or accomplishments.\n"
            "- Return only the final tailored resume text, with no markdown code fences or commentary.\n"
            "- Keep the formatting readable as plain text.\n\n"
            f"Candidate Name: {profile.name}\n"
            f"Candidate Location: {profile.location}\n"
            f"Candidate Email: {profile.email}\n"
            f"Candidate Phone: {profile.phone_number}\n"
            f"Candidate LinkedIn: {profile.linkedin_url}\n\n"
            f"Base Tailoring Prompt:\n{base_prompt or 'Keep the resume accurate and tailored.'}\n\n"
            f"Suggested Focus Summary:\n{heuristic.summary}\n\n"
            f"Matched Keywords:\n{', '.join(heuristic.top_keywords) if heuristic.top_keywords else 'None'}\n\n"
            f"Job Description:\n{job_description.strip()}\n\n"
            f"Base Resume:\n{profile.resume_text.strip()}"
        )


class ResumeGenerationService:
    def __init__(self, repository: GenerationRepository, settings: Settings) -> None:
        self.repository = repository
        self.settings = settings
        self.heuristic_provider = HeuristicResumeGenerator()

    async def create_generation(self, *, profile: Profile, job_description: str) -> Generation:
        provider = self._select_provider()
        generated = await provider.generate(profile=profile, job_description=job_description)
        generation = Generation(
            profile_id=profile.id,
            job_description=job_description,
            generated_resume=generated.body,
            generated_summary=generated.summary,
            top_keywords=", ".join(generated.top_keywords),
        )
        return await self.repository.create(generation)

    def _select_provider(self) -> ResumeProvider:
        provider = self.settings.generation_provider.lower().strip()
        if provider == "heuristic":
            return self.heuristic_provider
        if provider == "openai":
            return OpenAIResumeGenerator(settings=self.settings, fallback=self.heuristic_provider)
        if provider == "auto":
            if self.settings.openai_api_key:
                return OpenAIResumeGenerator(settings=self.settings, fallback=self.heuristic_provider)
            return self.heuristic_provider
        raise ConfigurationError("generation_provider must be one of: auto, openai, heuristic.")
