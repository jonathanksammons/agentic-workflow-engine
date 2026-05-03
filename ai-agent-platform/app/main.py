import time
from collections import defaultdict, deque
from collections.abc import Callable

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware

from app.agents.decision_agent import DecisionAgent
from app.ai.reasoning import generate_reasoning
from app.config import get_settings
from app.models.schemas import AgentRunRequest, AgentRunResponse
from app.utils.logger import configure_logging
from app.workflows.access_flow import AccessFlow
from app.workflows.onboarding_flow import OnboardingFlow

configure_logging()
settings = get_settings()

app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["content-type"],
)

_rate_limit_store: defaultdict[str, deque[float]] = defaultdict(deque)


def _enforce_rate_limit(client_id: str, now: Callable[[], float] = time.time) -> None:
    current_time = now()
    request_times = _rate_limit_store[client_id]
    while request_times and current_time - request_times[0] > settings.rate_limit_window_seconds:
        request_times.popleft()
    if len(request_times) >= settings.rate_limit_max_requests:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
        )
    request_times.append(current_time)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/run-agent", response_model=AgentRunResponse)
def run_agent(payload: AgentRunRequest, request: Request) -> dict:
    client_id = request.client.host if request.client else "unknown"
    _enforce_rate_limit(client_id)

    if payload.agent == "onboarding":
        result = OnboardingFlow().run(payload.data)
    elif payload.agent == "access":
        result = AccessFlow().run(payload.data)
    elif payload.agent == "decision":
        result = DecisionAgent().run(payload.data)
    else:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported agent")

    insights = generate_reasoning(result["metrics"], result["decision"], result["context"])
    return {
        "decision": result["decision"],
        "metrics": result["metrics"],
        "insights": insights,
    }
