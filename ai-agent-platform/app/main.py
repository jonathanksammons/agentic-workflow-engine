import json
import logging
import sqlite3
import uuid
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.agents.decision_agent import DecisionAgent
from app.ai.reasoning import generate_reasoning
from app.config import get_settings
from app.models.schemas import (
    AgentRunRequest,
    AgentRunResponse,
    ApprovalRequest,
    ApprovalResponse,
    PolicyVersionRequest,
)
from app.storage.database import (
    create_decision_record,
    create_policy_version,
    get_decision,
    init_db,
    list_decisions,
    list_policy_versions,
)
from app.utils.logger import configure_logging, reset_request_id, set_request_id
from app.utils.rate_limiter import RateLimiter
from app.workflows.access_flow import AccessFlow
from app.workflows.approval_flow import ApprovalFlow
from app.workflows.incident_flow import IncidentFlow
from app.workflows.onboarding_flow import OnboardingFlow
from app.workflows.procurement_flow import ProcurementFlow

configure_logging()
settings = get_settings()
logger = logging.getLogger(__name__)
rate_limiter = RateLimiter()

app = FastAPI(title=settings.app_name, version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=False,
    allow_methods=["POST", "GET", "OPTIONS"],
    allow_headers=["content-type", "x-request-id"],
    expose_headers=["x-request-id"],
)
app.mount("/static", StaticFiles(directory=Path(__file__).resolve().parent / "static"), name="static")

init_db()


@app.middleware("http")
async def request_context(request: Request, call_next):
    request_id = request.headers.get("x-request-id") or f"req_{uuid.uuid4().hex}"
    request.state.request_id = request_id
    token = set_request_id(request_id)
    try:
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        logger.info("%s %s -> %s", request.method, request.url.path, response.status_code)
        return response
    finally:
        reset_request_id(token)


def _current_policy() -> dict:
    policy_path = Path(__file__).resolve().parent / "knowledge" / "policies.json"
    return json.loads(policy_path.read_text(encoding="utf-8"))


def _requires_approval(decision: str) -> bool:
    return decision in {
        "approval_required",
        "manual_review",
        "onboard_with_manual_review",
        "recommend_with_controls",
        "do_not_recommend_without_escalation",
        "reject_or_escalate",
        "escalate_incident",
        "contain_and_investigate",
    }


def _run_selected_agent(payload: AgentRunRequest) -> dict:
    if payload.agent == "onboarding":
        return OnboardingFlow().run(payload.data)
    if payload.agent == "access":
        return AccessFlow().run(payload.data)
    if payload.agent == "decision":
        return DecisionAgent().run(payload.data)
    if payload.agent == "procurement":
        return ProcurementFlow().run(payload.data)
    if payload.agent == "incident":
        return IncidentFlow().run(payload.data)
    raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported agent")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/")
def root():
    return RedirectResponse(url="/ui")


@app.get("/ui")
def ui():
    return FileResponse(Path(__file__).resolve().parent / "static" / "index.html")


@app.post("/run-agent", response_model=AgentRunResponse)
def run_agent(payload: AgentRunRequest, request: Request) -> dict:
    client_id = request.client.host if request.client else "unknown"
    rate_limiter.enforce(client_id)

    result = _run_selected_agent(payload)
    insights = generate_reasoning(result["metrics"], result["decision"], result["context"])
    decision_status = "pending_approval" if _requires_approval(result["decision"]) else "completed"
    record = create_decision_record(
        request_id=request.state.request_id,
        agent=payload.agent,
        decision=result["decision"],
        status=decision_status,
        policy_version=result["context"].get("policy_version"),
        request_data=payload.data,
        metrics=result["metrics"],
        insights=insights,
        context=result["context"],
    )
    logger.info("Decision persisted: %s", record["id"])
    return {
        "decision_id": record["id"],
        "request_id": request.state.request_id,
        "status": decision_status,
        "decision": result["decision"],
        "metrics": result["metrics"],
        "insights": insights,
    }


@app.get("/decisions")
def decisions(limit: int = 50) -> dict[str, list[dict]]:
    return {"items": list_decisions(limit)}


@app.get("/decisions/{decision_id}")
def decision(decision_id: str) -> dict:
    try:
        return get_decision(decision_id)
    except KeyError:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="decision not found")


@app.post("/approvals", response_model=ApprovalResponse)
def approve_decision(payload: ApprovalRequest, request: Request) -> dict:
    return ApprovalFlow().run(payload.model_dump(), request.state.request_id)


@app.get("/policies")
def policies() -> dict:
    return {
        "active": _current_policy(),
        "versions": list_policy_versions(),
    }


@app.post("/policies/versions")
def policy_version(payload: PolicyVersionRequest, request: Request) -> dict:
    try:
        return create_policy_version(
            version=payload.version,
            created_by=payload.created_by,
            policies=payload.policies,
            notes=payload.notes,
            request_id=request.state.request_id,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="policy version already exists")
