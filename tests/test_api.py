from pathlib import Path

from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import build_app


def make_settings(tmp_path: Path, **overrides) -> Settings:
    db_path = tmp_path / "test.db"
    return Settings(database_url=f"sqlite+aiosqlite:///{db_path}", **overrides)


def test_health(tmp_path: Path) -> None:
    with TestClient(build_app(make_settings(tmp_path))) as client:
        response = client.get("/api/health")
        assert response.status_code == 200
        assert response.json()["status"] == "ok"
        assert response.json()["generation_provider"] == "auto"
        assert response.headers["X-Request-ID"]


def test_profile_crud_generation_overview_and_upload_flow(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, generation_provider="heuristic", max_resume_upload_mb=2)
    with TestClient(build_app(settings)) as client:
        profile_payload = {
            "name": "Derrick Crawford",
            "location": "Dallas, TX",
            "email": "derrick@example.com",
            "phone_number": "111-111-1111",
            "linkedin_url": "https://linkedin.com/in/derrick",
            "base_prompt": "Keep the resume truthful and targeted.",
            "resume_text": "Derrick Crawford\nSUMMARY\nBackend engineer with Python and FastAPI experience.\nSKILLS\nPython | FastAPI | PostgreSQL | AWS\nEXPERIENCE\nBuilt APIs and backend systems.",
            "resume_original_filename": "DerrickCrawford.docx",
        }

        created = client.post("/api/profiles", json=profile_payload)
        assert created.status_code == 201
        created_profile = created.json()
        assert created_profile["name"] == "Derrick Crawford"

        listed = client.get("/api/profiles")
        assert listed.status_code == 200
        assert listed.json()["page"]["total"] == 1

        upload = client.post(
            f"/api/profiles/{created_profile['id']}/resume-upload",
            files={"file": ("resume.txt", b"Derrick Crawford\nSUMMARY\nPython backend engineer\nSKILLS\nPython | FastAPI | AWS")},
        )
        assert upload.status_code == 200
        assert upload.json()["filename"] == "resume.txt"
        assert upload.json()["extracted_characters"] > 20

        updated = client.patch(
            f"/api/profiles/{created_profile['id']}",
            json={"location": "Remote"},
        )
        assert updated.status_code == 200
        assert updated.json()["location"] == "Remote"

        generation_payload = {
            "profile_id": created_profile["id"],
            "job_description": "We are hiring a Senior Backend Engineer with Python, FastAPI, PostgreSQL, AWS, and microservices experience.",
        }
        generated = client.post("/api/generations", json=generation_payload)
        assert generated.status_code == 201
        generation = generated.json()
        assert generation["profile_id"] == created_profile["id"]
        assert "Python" in generation["generated_resume"]
        assert generation["generated_summary"]

        dashboard = client.get("/api/dashboard/summary")
        assert dashboard.status_code == 200
        dashboard_payload = dashboard.json()
        assert dashboard_payload["profile_count"] == 1
        assert dashboard_payload["generation_count"] == 1
        assert len(dashboard_payload["recent_generations"]) == 1

        overview = client.get(f"/api/profiles/{created_profile['id']}/overview")
        assert overview.status_code == 200
        overview_payload = overview.json()
        assert overview_payload["generation_count"] == 1
        assert len(overview_payload["recent_generations"]) == 1

        generation_list = client.get(f"/api/generations?profile_id={created_profile['id']}")
        assert generation_list.status_code == 200
        assert generation_list.json()["page"]["total"] == 1

        deleted = client.delete(f"/api/profiles/{created_profile['id']}")
        assert deleted.status_code == 204


def test_missing_profile_returns_structured_error(tmp_path: Path) -> None:
    with TestClient(build_app(make_settings(tmp_path))) as client:
        response = client.get("/api/profiles/missing-id")
        assert response.status_code == 404
        payload = response.json()
        assert payload["error"]["code"] == "profile_not_found"
        assert payload["error"]["request_id"]


def test_upload_rejects_unsupported_file_type(tmp_path: Path) -> None:
    with TestClient(build_app(make_settings(tmp_path))) as client:
        created = client.post(
            "/api/profiles",
            json={
                "name": "Test",
                "resume_text": "Existing resume content to satisfy generation rules.",
            },
        )
        profile_id = created.json()["id"]
        upload = client.post(
            f"/api/profiles/{profile_id}/resume-upload",
            files={"file": ("resume.exe", b"bad")},
        )
        assert upload.status_code == 422
        assert upload.json()["error"]["code"] == "validation_error"


def test_upload_rejects_oversized_file(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, max_resume_upload_mb=1)
    with TestClient(build_app(settings)) as client:
        created = client.post(
            "/api/profiles",
            json={
                "name": "Test",
                "resume_text": "Existing resume content to satisfy generation rules.",
            },
        )
        profile_id = created.json()["id"]
        upload = client.post(
            f"/api/profiles/{profile_id}/resume-upload",
            files={"file": ("resume.txt", b"a" * (1024 * 1024 + 1))},
        )
        assert upload.status_code == 422
        assert upload.json()["error"]["code"] == "validation_error"


def test_pagination_validation_is_structured(tmp_path: Path) -> None:
    with TestClient(build_app(make_settings(tmp_path))) as client:
        response = client.get("/api/profiles?limit=0")
        assert response.status_code == 422
        assert response.json()["error"]["code"] == "invalid_limit"


def test_openai_provider_uses_stubbed_client(tmp_path: Path, monkeypatch) -> None:
    from app.services import resume_generator as generator_module

    class FakeResponses:
        async def create(self, *, model, input):
            class FakeResponse:
                output_text = "LIVE SMOKE\nSUMMARY\nTailored with OpenAI\nSKILLS\nPython | FastAPI | AWS"
            return FakeResponse()

    class FakeAsyncOpenAI:
        def __init__(self, api_key):
            self.api_key = api_key
            self.responses = FakeResponses()

    monkeypatch.setattr(generator_module, "AsyncOpenAI", FakeAsyncOpenAI)

    settings = make_settings(
        tmp_path,
        generation_provider="openai",
        openai_api_key="test-key",
        openai_model="gpt-5",
    )
    with TestClient(build_app(settings)) as client:
        created = client.post(
            "/api/profiles",
            json={
                "name": "LLM Candidate",
                "resume_text": "LLM Candidate\nSUMMARY\nPython engineer\nSKILLS\nPython | FastAPI | AWS",
            },
        )
        profile_id = created.json()["id"]
        generated = client.post(
            "/api/generations",
            json={
                "profile_id": profile_id,
                "job_description": "Senior Backend Engineer role requiring Python, FastAPI, and AWS.",
            },
        )
        assert generated.status_code == 201
        assert "Tailored with OpenAI" in generated.json()["generated_resume"]
