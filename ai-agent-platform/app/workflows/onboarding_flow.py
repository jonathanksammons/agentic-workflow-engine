from typing import Any

from fastapi import HTTPException, status

from app.agents.onboarding_agent import OnboardingAgent


class OnboardingFlow:
    def __init__(self) -> None:
        self.agent = OnboardingAgent()

    def run(self, data: dict[str, Any]) -> dict[str, Any]:
        if not data.get("user_id"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="user_id is required")
        if not (data.get("role") or data.get("requested_role")):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="role is required")
        return self.agent.run(data)
