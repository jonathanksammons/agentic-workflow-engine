from typing import Any

from app.agents.base_agent import BaseAgent
from app.analysis.metrics import interpret_metrics
from app.simulation.engine import run_simulation


class AccessAgent(BaseAgent):
    scenario_type = "access_control"

    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        simulation = run_simulation(self.scenario_type, input_data)
        metrics = interpret_metrics(simulation)

        employment_type = str(input_data.get("employment_type", "")).lower()
        system_category = str(input_data.get("system_category") or input_data.get("system") or "").lower()
        data_sensitivity = str(
            input_data.get("data_sensitivity") or input_data.get("data_classification") or ""
        ).lower()
        access_level = str(input_data.get("access_level", "")).lower()
        approval = bool(input_data.get("approval", False))

        policy_hits: list[str] = []
        decision = "allow"

        if employment_type == "contractor" and system_category == "financial":
            decision = "deny"
            policy_hits.append("contractor_finance_block")
        elif data_sensitivity in {"high", "restricted", "financial", "pii"} and not approval:
            decision = "approval_required"
            policy_hits.append("high_sensitivity_requires_approval")
        elif access_level == "admin" and metrics["risk_score"] > 0.35:
            decision = "deny"
            policy_hits.append("admin_access_requires_low_risk")
        elif metrics["risk_score"] >= 0.72:
            decision = "deny"
        elif metrics["risk_score"] >= 0.5:
            decision = "manual_review"

        return {
            "decision": decision,
            "metrics": metrics,
            "context": {
                "policy_hits": policy_hits,
                "policy_version": self.policies["version"],
            },
        }
