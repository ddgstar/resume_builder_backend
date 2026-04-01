# Backend

## Run

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install ".[dev]"
uvicorn app.main:app --reload
```

## Test

```bash
source .venv/bin/activate
PYTHONPATH=. pytest
```

## Environment

Optional environment variables:

- `ARB_DATABASE_URL`
- `ARB_GENERATION_PROVIDER=auto|openai|heuristic`
- `ARB_OPENAI_API_KEY`
- `ARB_OPENAI_MODEL`
- `ARB_MAX_RESUME_UPLOAD_MB`
