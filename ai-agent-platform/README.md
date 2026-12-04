# AI Agent Platform

`ai-agent-platform` is an AI-native FastAPI backend for simulating internal business workflows, running policy-aware agents, and returning structured decision explanations.

The platform is built as a production-style MVP: deterministic simulation, modular agents, workflow validation, persisted decision records, audit logs, policy version storage, approval actions, Redis-ready rate limiting, request IDs, structured JSON logs, tests, linting, Docker, and CI.

For command-by-command setup, see [SETUP.md](SETUP.md).

## Summary

This app is a decision helper for internal company workflows.

Imagine a manager, security admin, IT operator, procurement reviewer, or operations lead needs to answer questions like:

- Should this contractor be allowed into a financial system?
- What access should a new employee receive during onboarding?
- Is this business request low enough risk to recommend?
- Does this vendor purchase need extra approval?
- Should this incident be monitored, investigated, or escalated?

Normally, those decisions require someone to check policies, think through risk, write down a reason, and keep a record. This app simulates that process.

The app does four main things:

1. It collects structured information about a request.
2. It runs a deterministic simulation model that scores the request.
3. It applies simple company policy logic through an agent.
4. It returns a clear decision, explanation, and permanent record.

The app is a internal decision console. A user fills out a form, clicks `Run Agent`, and the app says:

```text
Decision: approval_required
Status: pending_approval
Risk: medium
Reason: The request touches sensitive data and does not have approval yet.
Recommendation: Send this to a manager before granting access.
```

The app keeps the decision structured. It does not return a loose paragraph that is hard to track. It returns a machine-readable result with a decision, score, risk level, confidence level, explanation, and saved decision ID.

### What Problem This Solves

Many internal decisions are repetitive but still require judgment. For example, access requests, employee onboarding, procurement approvals, and incident triage usually follow company rules. People still need to make the final call, but software can help them review the same kinds of signals consistently.

This app is an MVP version of that idea. It gives you:

- one place to submit internal workflow requests
- consistent scoring logic
- policy-aware recommendations
- AI-style explanations
- saved decision history
- approval and rejection actions
- a simple web UI for non-technical users

### What The App Is Not

This app is not a fully deployed enterprise security product yet.

It does not connect to real HR systems, identity providers, ticketing systems, vendor databases, asset inventories, or production policy engines. The current data is user-entered through forms, and the simulation model is intentionally lightweight.

That is by design for the MVP. The app proves the shape of the platform: workflows come in, agents reason over them, risk is scored, decisions are saved, and humans can approve or reject them.

In a real production version, the same structure would stay in place, but the inputs would come from real systems like Okta, Azure AD, Jira, ServiceNow, Workday, vendor management tools, data catalogs, and security monitoring platforms.

## User Interface

The platform includes a simple browser GUI served by FastAPI:

```text
http://127.0.0.1:8000/ui
```

The UI supports:

- running all five workflows without writing JSON by hand
- loading sample inputs
- viewing risk, confidence, decision status, and AI insights
- inspecting raw JSON responses
- refreshing persisted decision history
- approving or rejecting pending decisions
- viewing active policies and stored policy versions

No frontend build step is required. The GUI lives in `app/static/` and calls the same backend API used by external clients.

### How To Think About The Frontend

The frontend is the control panel for the backend.

Without the frontend, a developer would have to send JSON requests manually to the API. With the frontend, a normal user can choose a workflow, fill out a form, run the agent, read the result, and take an approval action without touching code.

The screen is divided into a few practical areas.

### Left Sidebar

The left sidebar is where the user chooses what kind of work they want the app to evaluate.

The workflow buttons are:

- `Access`: used when someone is asking for access to a system or dataset.
- `Onboarding`: used when a new person is joining and needs a role/access recommendation.
- `Decision`: used for general recommendation support when the request does not fit another category.
- `Procurement`: used when a purchase or vendor request needs review.
- `Incident`: used when an operational or security incident needs triage.

When the user clicks one of these buttons, the form in the main area changes. Each workflow asks for different information because each workflow is trying to answer a different kind of question.

At the bottom of the sidebar is `Backend URL`. In normal local development, this should stay:

```text
http://127.0.0.1:8000
```

The small status indicator tells the user whether the frontend can reach the backend. If it says the backend is offline, the user probably needs to run:

```powershell
.\scripts\start-all.ps1
```

### Request Panel

The request panel is the main input form.

This is where the user enters the facts the agent should evaluate. The fields change depending on the selected workflow.

For `Access`, the form asks about things like:

- user ID
- employment type
- role
- target system
- system category
- data sensitivity
- access level
- whether approval already exists

The purpose is to answer: should this person get this access?

For `Onboarding`, the form asks about:

- user ID
- employment type
- current or requested role
- data sensitivity

The purpose is to answer: what kind of access should this new person receive, and does onboarding need review?

For `Decision`, the form asks about:

- decision type
- role
- system
- data sensitivity
- approval

The purpose is to answer: is this general request recommended, recommended with controls, or too risky without escalation?

For `Procurement`, the form asks about:

- purchase request ID
- vendor name
- vendor risk
- amount
- data sensitivity

The purpose is to answer: can this purchase be automatically approved, does it need approval, or should it be escalated?

For `Incident`, the form asks about:

- incident ID
- severity
- affected system
- data sensitivity

The purpose is to answer: should the team monitor this, investigate it, or escalate it immediately?

The `Load Sample` button fills the form with realistic sample values. This is useful for demos, testing, and learning what kind of data each workflow expects.

The `Run Agent` button submits the form to the backend. The backend validates the data, runs the selected agent, saves the decision, and sends the result back to the UI.

### Latest Result Panel

The latest result panel shows the most recent decision returned by the backend.

It includes:

- `Decision`: the agent's recommendation, such as `allow`, `deny`, `approval_required`, or `escalate_incident`.
- `Status`: whether the decision is complete or waiting for human approval.
- `Risk Score`: a number from `0.0` to `1.0` showing modeled risk.
- `Confidence`: a number from `0.0` to `1.0` showing how stable the model thinks its result is.
- `AI Insights`: a short explanation of what happened and what to do next.
- `Raw JSON`: the exact API response for technical inspection.

The result panel is designed for both non-technical and technical users. A non-technical user can read the decision and AI insights. A developer or analyst can open the raw JSON to see exactly what the API returned.

### Decision History

The decision history section shows saved decisions from the backend database.

Every time a user runs an agent, the backend creates a decision record. That record includes:

- decision ID
- request ID
- agent type
- decision
- status
- metrics
- insights
- request snapshot
- policy version reference

This section matters because internal decisions should not disappear after the page refreshes. A decision platform needs history so people can review what was decided, when it was decided, and what the model saw at the time.

Clicking a decision in the history copies that decision ID into the approval form. This makes it easier to approve or reject pending decisions.

### Approval Action

The approval panel lets a human approve or reject a decision.

Some decisions are intentionally not final. For example, if the app returns `approval_required`, the status becomes:

```text
pending_approval
```

That means the system is saying: this request should not be automatically completed. A person needs to review it.

The approval form asks for:

- `Decision ID`: the saved decision to update.
- `Actor`: the person taking the approval action.
- `Action`: approve or reject.
- `Notes`: a short explanation of why the action was taken.

When the user submits the approval, the backend updates the decision status and writes an audit event.

### Policies Panel

The policies panel shows the active mock company policies and any stored policy versions.

The current active policy file includes simple rules like:

- contractors cannot access financial systems
- high sensitivity data requires approval
- admin access requires low modeled risk
- high-value procurement needs review
- high-severity incidents need escalation

This section exists so users can see the policy context behind decisions. In a larger production app, this area would likely become a policy management screen where authorized users can draft, review, approve, and activate new policy versions.

### What A Normal User Workflow Looks Like

A typical user flow looks like this:

1. Start the backend.
2. Open `http://127.0.0.1:8000/ui`.
3. Pick a workflow from the left sidebar.
4. Fill out the request form or click `Load Sample`.
5. Click `Run Agent`.
6. Read the decision, risk score, confidence score, and AI insights.
7. If the decision is pending approval, approve or reject it in the approval panel.
8. Refresh decision history to confirm the record was saved.

The goal is to make the backend usable by someone who does not know how to call an API manually.

## What It Does

1. A client submits a workflow request to `POST /run-agent`.
2. FastAPI validates the payload and applies rate limiting.
3. The orchestrator routes the request to the selected workflow or agent.
4. The agent runs deterministic decision simulation.
5. The analysis layer maps numeric scores into risk and confidence levels.
6. The LLM reasoning layer returns concise structured insights.
7. The platform persists the decision and writes an audit log event.
8. The API returns a JSON response with `decision_id`, `request_id`, status, metrics, and insights.

## Architecture

```text
User Input
  -> FastAPI API
  -> Request ID + Rate Limiting
  -> Workflow Layer
  -> Agent Orchestrator
  -> Simulation Engine
  -> Analysis Layer
  -> LLM Reasoning Layer
  -> SQLite Persistence + Audit Log
  -> Structured API Response
```

Key modules:

- `app/main.py`: FastAPI routes, request IDs, CORS, rate limiting, orchestration.
- `app/agents/`: object-oriented agent implementations.
- `app/workflows/`: workflow-specific validation and coordination.
- `app/simulation/`: deterministic scenario modeling.
- `app/analysis/`: risk and confidence interpretation.
- `app/knowledge/policies.json`: active mock policy knowledge base.
- `app/storage/`: SQLite persistence for decisions, audit logs, policy versions, and approvals.
- `app/ai/`: mock/real LLM client and structured reasoning prompt.
- `app/utils/`: JSON logging and Redis-capable rate limiter.
- `app/static/`: browser GUI for workflow runs, approvals, decisions, and policies.
- `scripts/start-all.ps1`: local Windows startup script for the backend and GUI.
- `scripts/stop-all.ps1`: local Windows shutdown script for backend and Docker-related processes.
- `.github/workflows/ai-agent-platform-ci.yml`: CI workflow at the repository root for linting, tests, and container builds.
- `tests/`: API and simulation coverage.

## Agents and Workflows

Supported `agent` values:

- `access`: allow, deny, require approval, or route to manual review.
- `onboarding`: recommend role/access bundles and flag risky onboarding cases.
- `decision`: general recommendation support.
- `procurement`: evaluate purchase requests by amount, vendor risk, and data sensitivity.
- `incident`: evaluate incident severity and recommend monitoring, containment, or escalation.

Workflows validate the required fields before running an agent. That keeps the simulation layer focused on scoring and keeps API error handling predictable.

## Simulation Engine

The simulation engine is intentionally deterministic. It is not calling an LLM and it is not using real enterprise telemetry. It is a stable decision model that turns structured input into repeatable screening metrics.

The core function is:

```python
run_simulation(scenario_type: str, input_data: dict)
```

It returns:

```json
{
  "risk_score": 0.52,
  "confidence": 0.73,
  "factors": {
    "role_sensitivity": 0.45,
    "data_sensitivity": 0.78,
    "policy_strictness": 0.54
  }
}
```

### Deterministic Seeding

The engine serializes `scenario_type` and `input_data`, hashes that payload with SHA-256, and uses the hash as a pseudo-random seed. That means:

- the same request produces the same numbers every time
- different requests can vary slightly
- tests are stable
- mock mode still feels realistic without becoming unpredictable

This is useful for an MVP because you can demo realistic variance without depending on live data sources.

### Factor Calculation

The model calculates three main factors.

`role_sensitivity` measures how sensitive the user role, employment type, vendor risk, or incident severity is. For example, an intern is lower sensitivity than an admin; a high-risk vendor is higher sensitivity than a low-risk vendor.

`data_sensitivity` measures the sensitivity of the requested system, data classification, purchase context, or incident scope. Production systems, financial data, PII, restricted data, and critical incident systems increase this value.

`policy_strictness` represents how restrictive policy should be for the request. It increases when approval is missing, admin access is requested, the actor is a contractor, the request is high value, or the incident severity is high.

### Scenario Adjustments

Each scenario starts with the same scoring model, then applies domain-specific adjustments:

- `onboarding`: focuses on role and employment type.
- `access_control`: weighs role, system, data sensitivity, approval, and access level.
- `decision_support`: adds a small policy strictness increase for general governance.
- `procurement`: factors in purchase amount and vendor risk.
- `incident_response`: factors in severity and affected system sensitivity.

### Risk Formula

The normalized `risk_score` is calculated from weighted factors:

```text
risk_score =
  0.38 * role_sensitivity
  + 0.36 * data_sensitivity
  + 0.26 * policy_strictness
  + deterministic_variation
```

The result is clamped between `0.0` and `1.0`.

Risk levels are mapped as:

- `0.00-0.39`: low
- `0.40-0.69`: medium
- `0.70-1.00`: high

### Confidence Formula

`confidence` estimates how stable the modeled decision is. It starts high, then decreases as risk and deterministic variation increase.

High confidence means the model had enough consistent signal to make a cleaner recommendation. Lower confidence means the platform should lean toward review, approval, or additional context.

Confidence levels are mapped as:

- `0.75-1.00`: high
- `0.50-0.74`: medium
- `0.00-0.49`: low

### What The Simulation Is Not

The simulation is not a real compliance engine, security engine, procurement engine, or incident response engine. It is a deterministic screening model. In a production deployment, these factors would be fed by real identity, policy, asset, vendor, ticketing, and governance systems.

## Persistence and Audit Logs

The platform uses SQLite by default:

```text
APP_DB_PATH=data/platform.db
```

Persisted data includes:

- decision records
- request payload snapshots
- metrics
- insights
- policy version references
- audit events
- approval actions
- stored policy version drafts

Every `POST /run-agent` call creates a decision record and a `decision.created` audit event.

## Policy Versioning and Approvals

The active runtime policy still lives in `app/knowledge/policies.json`. New policy versions can also be stored through the API as versioned records for governance workflows.

Approval-related decisions return:

```json
{
  "status": "pending_approval"
}
```

Approvers can call `POST /approvals` to mark a decision as `approved` or `rejected`. Approval actions are persisted and audited.

## LLM Reasoning

The platform defaults to mock LLM mode:

```text
USE_MOCK_LLM=true
```

Mock mode makes no OpenAI calls and returns deterministic structured JSON.

Real LLM mode:

```text
USE_MOCK_LLM=false
OPENAI_API_KEY=your-real-openai-api-key
```

The real LLM path uses:

- JSON-only prompt
- `temperature=0.2`
- `max_tokens=150`
- timeout handling
- fallback to mock reasoning if the API fails or returns invalid JSON

## API

### `GET /health`

Returns a basic backend health check.

```json
{
  "status": "ok"
}
```

### `GET /`

Redirects to the browser UI at `/ui`.

### `GET /ui`

Serves the static browser interface from `app/static/index.html`.

### `POST /run-agent`

Request:

```json
{
  "agent": "access",
  "data": {
    "user_id": "u-123",
    "employment_type": "contractor",
    "system": "financial",
    "system_category": "financial",
    "data_sensitivity": "financial"
  }
}
```

Response:

```json
{
  "decision_id": "dec_...",
  "request_id": "req_...",
  "status": "completed",
  "decision": "deny",
  "metrics": {
    "risk_score": 0.682,
    "confidence": 0.696,
    "factors": {
      "role_sensitivity": 0.45,
      "data_sensitivity": 0.78,
      "policy_strictness": 0.54
    },
    "risk_level": "medium",
    "confidence_level": "medium"
  },
  "insights": {
    "summary": "Decision 'deny' was produced with medium modeled risk.",
    "risk": "medium",
    "reason": "Risk score is 0.682 with medium confidence.",
    "recommendation": "Proceed according to policy controls and retain the decision record."
  }
}
```

### `GET /decisions`

Returns recent persisted decisions.

### `GET /decisions/{decision_id}`

Returns one persisted decision record.

### `POST /approvals`

```json
{
  "decision_id": "dec_...",
  "actor": "manager@example.com",
  "action": "approve",
  "notes": "Approved by budget owner."
}
```

### `GET /policies`

Returns the active JSON policy and stored policy versions.

### `POST /policies/versions`

Stores a new draft policy version.

## Local Operations

The project includes PowerShell scripts for common local operations.

Start the backend and GUI:

```powershell
.\scripts\start-all.ps1
```

The script:

- creates `.env` from `.env.example` if needed
- adds missing newer environment variables to older `.env` files
- creates `.venv` if needed
- installs dependencies
- stops conflicting backend processes
- starts Uvicorn on port `8000`
- verifies `/health`
- prints the GUI URL

Stop backend-related processes:

```powershell
.\scripts\stop-all.ps1
```

The shutdown script stops:

- the backend process started by `start-all.ps1`
- Uvicorn `app.main:app` processes when discoverable
- Python processes listening on port `8000`
- Docker containers created from the `ai-agent-platform` image

## CI

The repository includes GitHub Actions CI at:

```text
.github/workflows/ai-agent-platform-ci.yml
```

The CI pipeline runs:

- Python dependency installation
- Ruff linting
- pytest
- Docker image build

## Security Model

Implemented:

- OpenAI API key is read only from environment variables.
- No secrets are hardcoded.
- CORS is restricted to local development origins by default.
- Top-level request schemas reject unsupported fields.
- Workflows validate required input fields.
- LLM output is parsed into constrained JSON.
- Rate limiting supports Redis and falls back to local memory for development.
- Request IDs are attached to responses and structured logs.
- Decisions, approvals, and policy version events are audit logged.

Still needed before real production use:

- authentication and authorization
- tenant isolation
- database migrations
- encrypted secret management
- stronger policy approval lifecycle
- real integrations for identity, assets, tickets, vendors, and governance data
- centralized observability and alerting
