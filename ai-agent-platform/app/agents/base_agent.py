from abc import ABC, abstractmethod
import json
from pathlib import Path
from typing import Any


class BaseAgent(ABC):
    scenario_type: str

    def __init__(self) -> None:
        self.policies = self._load_policies()

    @staticmethod
    def _load_policies() -> dict[str, Any]:
        policy_path = Path(__file__).resolve().parents[1] / "knowledge" / "policies.json"
        return json.loads(policy_path.read_text(encoding="utf-8"))

    @abstractmethod
    def run(self, input_data: dict[str, Any]) -> dict[str, Any]:
        """Run the agent and return decision details."""
