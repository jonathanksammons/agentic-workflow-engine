from typing import Any


def risk_level(risk_score: float) -> str:
    if risk_score >= 0.7:
        return "high"
    if risk_score >= 0.4:
        return "medium"
    return "low"


def confidence_level(confidence: float) -> str:
    if confidence >= 0.75:
        return "high"
    if confidence >= 0.5:
        return "medium"
    return "low"


def interpret_metrics(simulation_output: dict[str, Any]) -> dict[str, Any]:
    return {
        **simulation_output,
        "risk_level": risk_level(float(simulation_output["risk_score"])),
        "confidence_level": confidence_level(float(simulation_output["confidence"])),
    }
