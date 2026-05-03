# Setup and Runbook

This file contains local setup, run, test, Docker, and troubleshooting commands for `ai-agent-platform`.

For architecture and behavior, see [README.md](README.md).

## Recommended Windows Workflow

From the project root:

```powershell
.\scripts\start-all.ps1
.\scripts\stop-all.ps1
```

`start-all.ps1` will:

- create `.env` from `.env.example` if missing
- ensure `USE_MOCK_LLM=true` exists
- create `.venv` if missing
- install dependencies
- stop conflicting local backend processes
- start uvicorn in the background
- verify `/health`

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
RATE_LIMIT_WINDOW_SECONDS=60
RATE_LIMIT_MAX_REQUESTS=120
```

Mock mode makes no OpenAI API calls.

To use OpenAI:

```text
USE_MOCK_LLM=false
OPENAI_API_KEY=your-real-openai-api-key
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

## Run Tests

```powershell
cd C:\Users\jsamm\Documents\code\github\agentic-workflow-engine\ai-agent-platform
$env:PYTHONPATH="."
.\.venv\Scripts\python.exe -m pytest -q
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

## Common Issues

### Health Check Fails On `localhost`

Use:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

The start script checks both `127.0.0.1` and `localhost`.

### Venv Has No Pip

If your default Python creates a venv without pip, install Python 3.11 or 3.12 from python.org and recreate `.venv`.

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
