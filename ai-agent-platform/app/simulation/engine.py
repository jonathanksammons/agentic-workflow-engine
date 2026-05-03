import hashlib
import json
import random
from typing import Any

from app.simulation.scenarios import DATA_SENSITIVITY, ROLE_SENSITIVITY, SYSTEM_SENSITIVITY


def _clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def _stable_random(scenario_type: str, input_data: dict[str, Any]) -> random.Random:
    payload = json.dumps({"scenario": scenario_type, "data": input_data}, sort_keys=True, default=str)
    digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    return random.Random(int(digest[:16], 16))


def _lookup(mapping: dict[str, float], value: Any, default: float) -> float:
    return mapping.get(str(value or "").lower(), default)


def run_simulation(scenario_type: str, input_data: dict[str, Any]) -> dict[str, Any]:
    """Run deterministic decision modeling for supported enterprise scenarios."""
    if scenario_type not in {"onboarding", "access_control", "decision_support"}:
        raise ValueError(f"Unsupported scenario_type: {scenario_type}")

    rng = _stable_random(scenario_type, input_data)

    role = input_data.get("role") or input_data.get("requested_role") or input_data.get("employment_type")
    data_classification = (
        input_data.get("data_sensitivity")
        or input_data.get("data_classification")
        or input_data.get("sensitivity")
    )
    system = input_data.get("system") or input_data.get("resource") or input_data.get("system_category")

    role_sensitivity = _lookup(ROLE_SENSITIVITY, role, 0.4)
    data_sensitivity = max(
        _lookup(DATA_SENSITIVITY, data_classification, 0.35),
        _lookup(SYSTEM_SENSITIVITY, system, 0.25),
    )

    policy_strictness = 0.42
    if input_data.get("approval") is False:
        policy_strictness += 0.18
    if input_data.get("access_level") == "admin":
        policy_strictness += 0.22
    if input_data.get("employment_type") == "contractor":
        policy_strictness += 0.12
    if scenario_type == "decision_support":
        policy_strictness += 0.06

    noise = rng.uniform(-0.055, 0.055)
    risk_score = _clamp(
        (0.38 * role_sensitivity)
        + (0.36 * data_sensitivity)
        + (0.26 * _clamp(policy_strictness))
        + noise
    )
    confidence = _clamp(0.82 - (abs(noise) * 2.1) - (0.16 * risk_score) + rng.uniform(-0.03, 0.03))

    return {
        "risk_score": round(risk_score, 3),
        "confidence": round(confidence, 3),
        "factors": {
            "role_sensitivity": round(role_sensitivity, 3),
            "data_sensitivity": round(data_sensitivity, 3),
            "policy_strictness": round(_clamp(policy_strictness), 3),
        },
    }
