from typing import Any

from app.agents.base_agent import BaseAgent
from app.analysis.metrics import interpret_metrics
from app.simulation.engine import run_simulation


class OnboardingAgent(BaseAgent):
    scenario_type = "onboarding"

    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        simulation = run_simulation(self.scenario_type, input_data)
        metrics = interpret_metrics(simulation)

        role = str(input_data.get("role") or input_data.get("requested_role") or "employee").lower()
        employment_type = str(input_data.get("employment_type") or role).lower()
        role_defaults = self.policies["role_defaults"]
        recommended_access = role_defaults.get(role, role_defaults.get(employment_type, ["email"]))

        if employment_type == "contractor":
            recommended_access = [item for item in recommended_access if "financial" not in item and item != "erp"]

        decision = "onboard_with_standard_access"
        if metrics["risk_level"] == "high":
            decision = "onboard_with_manual_review"

        return {
            "decision": decision,
            "metrics": metrics,
            "context": {
                "recommended_role": role,
                "recommended_access": recommended_access,
                "policy_version": self.policies["version"],
            },
        }
