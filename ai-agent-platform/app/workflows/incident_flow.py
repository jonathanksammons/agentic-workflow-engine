from typing import Any

from fastapi import HTTPException, status

from app.agents.incident_agent import IncidentAgent


class IncidentFlow:
    def __init__(self) -> None:
        self.agent = IncidentAgent()

    def run(self, data: dict[str, Any]) -> dict[str, Any]:
        if not data.get("incident_id"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="incident_id is required")
        if not data.get("severity"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="severity is required")
        if not data.get("system"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="system is required")
        return self.agent.run(data)
