from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AgentName = Literal["access", "onboarding", "decision", "procurement", "incident"]
RiskLevel = Literal["low", "medium", "high"]
ApprovalAction = Literal["approve", "reject"]


class AgentRunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: AgentName
    data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("data")
    @classmethod
    def data_must_not_be_empty(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("data must not be empty")
        return value


class SimulationMetrics(BaseModel):
    risk_score: float = Field(..., ge=0, le=1)
    confidence: float = Field(..., ge=0, le=1)
    factors: dict[str, float]


class InterpretedMetrics(SimulationMetrics):
    risk_level: RiskLevel
    confidence_level: Literal["low", "medium", "high"]


class InsightResponse(BaseModel):
    summary: str
    risk: str
    reason: str
    recommendation: str


class AgentRunResponse(BaseModel):
    decision_id: str
    request_id: str
    status: str
    decision: str
    metrics: InterpretedMetrics
    insights: InsightResponse


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    decision_id: str = Field(..., min_length=1)
    actor: str = Field(..., min_length=1, max_length=120)
    action: ApprovalAction
    notes: str = Field(default="", max_length=1000)


class ApprovalResponse(BaseModel):
    approval_id: str
    decision: dict[str, Any]


class PolicyVersionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: str = Field(..., min_length=1, max_length=80)
    created_by: str = Field(..., min_length=1, max_length=120)
    policies: dict[str, Any] = Field(default_factory=dict)
    notes: str = Field(default="", max_length=1000)

    @field_validator("policies")
    @classmethod
    def policies_must_not_be_empty(cls, value: dict[str, Any]) -> dict[str, Any]:
        if not value:
            raise ValueError("policies must not be empty")
        return value
