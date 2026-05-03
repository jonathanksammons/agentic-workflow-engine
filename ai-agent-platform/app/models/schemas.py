from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

AgentName = Literal["access", "onboarding", "decision"]
RiskLevel = Literal["low", "medium", "high"]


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
    decision: str
    metrics: InterpretedMetrics
    insights: InsightResponse
