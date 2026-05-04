# Setup and Runbook

This file contains local setup, run, test, Docker, Redis, and troubleshooting commands for `ai-agent-platform`.

For architecture and behavior, see [README.md](README.md).

## Recommended Windows Workflow

From the project root:

```powershell
.\scripts\start-all.ps1
.\scripts\stop-all.ps1
```

`start-all.ps1` will:

- create `.env` from `.env.example` if missing
- add missing required environment variables to older `.env` files
- create `.venv` if missing
- install dependencies
- stop conflicting local backend processes
- start uvicorn in the background
- verify `/health`

After startup, open:

```text
http://127.0.0.1:8000/ui
```

This is the easiest way to use the platform without writing API requests manually.

## One-Time Manual Setup

```powershell
cd C:\Users\jsamm\Documents\code\github\agentic-workflow-engine\ai-agent-platform
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
```

Do not repeatedly copy `.env.example` over `.env`. The `.env` file is your local config.

## Environment Variables

Default local development:

```text
USE_MOCK_LLM=true
OPENAI_API_KEY=your-openai-api-key
OPENAI_MODEL=gpt-4o-mini
LOG_LEVEL=INFO
CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:8000,http://127.0.0.1:8000
APP_DB_PATH=data/platform.db
RATE_LIMIT_BACKEND=redis
REDIS_URL=redis://localhost:6379/0
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=120
```

`USE_MOCK_LLM=true` means no OpenAI API calls are made.

To use OpenAI:

```text
USE_MOCK_LLM=false
OPENAI_API_KEY=your-real-openai-api-key
```

## Redis Rate Limiting

The app is configured for Redis-backed rate limiting:

```text
RATE_LIMIT_BACKEND=redis
REDIS_URL=redis://localhost:6379/0
```

If Redis is not running locally, the app logs a warning and falls back to in-memory rate limiting so development still works.

Optional local Redis with Docker:

```powershell
docker run --name ai-agent-platform-redis -p 6379:6379 -d redis:7-alpine
```

Stop it:

```powershell
docker stop ai-agent-platform-redis
docker rm ai-agent-platform-redis
```

## Run Manually

```powershell
cd C:\Users\jsamm\Documents\code\github\agentic-workflow-engine\ai-agent-platform
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

Open the GUI:

```powershell
Start-Process http://127.0.0.1:8000/ui
```

## Smoke Test API

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/run-agent `
  -ContentType 'application/json' `
  -Body '{
    "agent": "access",
    "data": {
      "user_id": "u-123",
      "employment_type": "contractor",
      "system": "financial",
      "system_category": "financial",
      "data_sensitivity": "financial"
    }
  }' | ConvertTo-Json -Depth 8
```

Expected decision:

```text
deny
```

## Approval Smoke Test

Use the `decision_id` returned from `/run-agent`:

```powershell
Invoke-RestMethod `
  -Method Post `
  -Uri http://127.0.0.1:8000/approvals `
  -ContentType 'application/json' `
  -Body '{
    "decision_id": "dec_replace_me",
    "actor": "manager@example.com",
    "action": "approve",
    "notes": "Approved after review."
  }' | ConvertTo-Json -Depth 8
```

## Run Tests and Lint

```powershell
cd C:\Users\jsamm\Documents\code\github\agentic-workflow-engine\ai-agent-platform
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m ruff check .
```

## Docker

Docker is optional for local development.

```powershell
docker build -t ai-agent-platform .
docker run --env-file .env -p 8000:8000 ai-agent-platform
```

## Stop Everything

```powershell
.\scripts\stop-all.ps1
```

This stops:

- backend processes started by `start-all.ps1`
- uvicorn `app.main:app` processes
- Python processes listening on port `8000`
- Docker containers created from the `ai-agent-platform` image

## CI

GitHub Actions workflow:

```text
.github/workflows/ai-agent-platform-ci.yml
```

It runs:

- dependency install
- Ruff lint
- pytest
- Docker image build

## Common Issues

### Health Check Fails On `localhost`

Use:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The start script checks both `127.0.0.1` and `localhost`.

### Redis Is Not Running

The app still starts. You will see a structured warning log and the rate limiter falls back to local memory.

For production, run Redis and keep:

```text
RATE_LIMIT_BACKEND=redis
```

### Real LLM Still Looks Mocked

Check:

```text
USE_MOCK_LLM=false
OPENAI_API_KEY=your-real-openai-api-key
```

If the key is missing, placeholder, invalid, or the API call fails, the platform intentionally falls back to mock reasoning.

### Port 8000 Already In Use

Run:

```powershell
.\scripts\stop-all.ps1
```

Then start again.
