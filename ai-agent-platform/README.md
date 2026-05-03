# AI Agent Platform

An AI-native internal backend platform for simulating organizational workflows, running intelligent agents, and producing structured decision explanations.

This project models enterprise decisions such as onboarding, access control, and general decision support. It combines deterministic simulation, policy-aware agents, risk analysis, and LLM-style reasoning behind a clean FastAPI API.

For setup and run commands, see [SETUP.md](SETUP.md).

## What It Does

1. A client submits an agent request to `/run-agent`.
2. The API validates the agent name and input payload.
3. The platform routes the request to the right workflow or agent.
4. The agent calls the deterministic simulation engine.
5. The analysis layer maps scores into risk and confidence levels.
6. The LLM reasoning layer returns a concise structured explanation.
7. The API returns a stable JSON decision response.

## Architecture

```text
User Input
  -> FastAPI /run-agent
  -> Agent Orchestrator
  -> Workflow Layer
  -> Simulation Engine
  -> Analysis Layer
  -> LLM Reasoning Layer
  -> Structured API Response
```

Key modules:

- `app/main.py`: FastAPI application, routing, CORS, and rate limiting.
- `app/agents/`: object-oriented agent implementations.
- `app/workflows/`: workflow validation and coordination.
- `app/simulation/`: deterministic decision simulation.
- `app/analysis/`: risk and confidence interpretation.
- `app/knowledge/policies.json`: mock enterprise policy knowledge base.
- `app/ai/`: mock/real LLM client and structured reasoning prompt.
- `app/models/schemas.py`: request and response models.

## Agents

### Onboarding Agent

Assigns recommended role and access based on user profile data. It applies default access bundles from the policy knowledge base and can require manual review when modeled risk is high.

### Access Agent

Decides whether to `allow`, `deny`, require `approval_required`, or send to `manual_review`. It applies mock enterprise policies such as:

- contractors cannot access financial systems
- high-sensitivity data requires approval
- admin access requires low modeled risk

### Decision Agent

Provides general-purpose decision support. It returns a recommendation based on modeled risk, confidence, and input context.

## Simulation Metrics

The simulation engine returns deterministic metrics. The same input always produces the same result.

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

### Risk Score

`risk_score` is a normalized value from `0.0` to `1.0`.

- `0.00-0.39`: low risk
- `0.40-0.69`: medium risk
- `0.70-1.00`: high risk

It is based on role sensitivity, data/system sensitivity, policy strictness, and deterministic scenario variation.

### Confidence

`confidence` is a normalized value from `0.0` to `1.0`.

It reflects how stable the modeled decision is. Lower confidence usually means the platform should recommend review, approval, or additional context.

### Factors

- `role_sensitivity`: how sensitive the user role or employment type is.
- `data_sensitivity`: how sensitive the requested system/data is.
- `policy_strictness`: how restrictive policy should be for the request.

These are screening signals, not real HR, security, or compliance determinations.

## LLM Reasoning

The platform defaults to mock LLM mode:

```text
USE_MOCK_LLM=true
```

Mock mode makes no OpenAI calls and returns deterministic structured insights.

Real LLM mode is enabled with:

```text
USE_MOCK_LLM=false
OPENAI_API_KEY=your-real-key
```

The real LLM path uses:

- structured JSON-only prompt
- `temperature=0.2`
- `max_tokens=150`
- timeout handling
- fallback to mock reasoning if OpenAI fails or returns invalid JSON

## API Contract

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

Supported agents:

- `access`
- `onboarding`
- `decision`

## Security Model

Implemented:

- Secrets are read from `.env`.
- OpenAI API key is never exposed to clients.
- Request models reject unsupported agent names and extra top-level fields.
- Workflow-level validation checks required fields.
- CORS is restricted to local development origins by default.
- Basic in-memory rate limiting placeholder exists.
- LLM output is parsed and constrained to structured JSON.

Not production-complete yet:

- No authentication or authorization on API clients.
- Rate limiting is in-memory and should be replaced with Redis or gateway limits.
- Policies are static JSON and not versioned through an approval workflow.
- No audit log persistence.
- No database yet.
- No distributed tracing or request IDs yet.

## Roadmap

1. Add API authentication and service tokens.
2. Persist decisions and audit logs.
3. Add policy versioning and approval workflows.
4. Add more workflow types.
5. Replace in-memory rate limiting with Redis.
6. Add request IDs and structured JSON logs.
7. Add CI with tests, linting, and container builds.
