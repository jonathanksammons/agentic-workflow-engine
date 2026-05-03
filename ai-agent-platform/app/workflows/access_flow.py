from typing import Any

from fastapi import HTTPException, status

from app.agents.access_agent import AccessAgent


class AccessFlow:
    def __init__(self) -> None:
        self.agent = AccessAgent()

    def run(self, data: dict[str, Any]) -> dict[str, Any]:
        if not data.get("user_id"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required")
        if not (data.get("system") or data.get("resource") or data.get("system_category")):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="system/resource is required")
        return self.agent.run(data)
