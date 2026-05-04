from typing import Any

from app.agents.base_agent import BaseAgent
from app.analysis.metrics import interpret_metrics
from app.simulation.engine import run_simulation


class ProcurementAgent(BaseAgent):
    scenario_type = "procurement"

    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        simulation = run_simulation(self.scenario_type, input_data)
        metrics = interpret_metrics(simulation)

        amount = float(input_data.get("amount") or 0)
        vendor_risk = str(input_data.get("vendor_risk") or "unknown").lower()
        policy_hits: list[str] = []

        if amount >= 100000 or vendor_risk == "high" or metrics["risk_level"] == "high":
            decision = "reject_or_escalate"
            policy_hits.append("high_value_or_high_risk_procurement_review")
        elif amount >= 25000 or vendor_risk == "unknown" or metrics["risk_level"] == "medium":
            decision = "approval_required"
            policy_hits.append("procurement_approval_required")
        else:
            decision = "auto_approve"

        return {
            "decision": decision,
            "metrics": metrics,
            "context": {
                "amount": amount,
                "vendor_risk": vendor_risk,
                "policy_hits": policy_hits,
                "policy_version": self.policies["version"],
            },
        }
