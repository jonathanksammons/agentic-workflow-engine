from typing import Any

from app.agents.base_agent import BaseAgent
from app.analysis.metrics import interpret_metrics
from app.simulation.engine import run_simulation


class IncidentAgent(BaseAgent):
    scenario_type = "incident_response"

    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        simulation = run_simulation(self.scenario_type, input_data)
        metrics = interpret_metrics(simulation)

        severity = str(input_data.get("severity") or "medium").lower()
        policy_hits: list[str] = []

        if severity in {"high", "critical"} or metrics["risk_level"] == "high":
            decision = "escalate_incident"
            policy_hits.append("high_severity_incident_requires_escalation")
        elif metrics["risk_level"] == "medium":
            decision = "contain_and_investigate"
        else:
            decision = "monitor"

        return {
            "decision": decision,
            "metrics": metrics,
            "context": {
                "severity": severity,
                "system": input_data.get("system"),
                "policy_hits": policy_hits,
                "policy_version": self.policies["version"],
            },
        }
