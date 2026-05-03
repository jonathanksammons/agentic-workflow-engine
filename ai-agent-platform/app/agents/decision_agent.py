from typing import Any

from app.agents.base_agent import BaseAgent
from app.analysis.metrics import interpret_metrics
from app.simulation.engine import run_simulation


class DecisionAgent(BaseAgent):
    scenario_type = "decision_support"

    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        simulation = run_simulation(self.scenario_type, input_data)
        metrics = interpret_metrics(simulation)

        if metrics["risk_level"] == "high":
            decision = "do_not_recommend_without_escalation"
        elif metrics["risk_level"] == "medium":
            decision = "recommend_with_controls"
        else:
            decision = "recommend"

        return {
            "decision": decision,
            "metrics": metrics,
            "context": {
                "decision_type": input_data.get("decision_type", "general"),
                "controls_required": metrics["risk_level"] != "low",
            },
        }
