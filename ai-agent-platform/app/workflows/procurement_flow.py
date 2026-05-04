from typing import Any

from fastapi import HTTPException, status

from app.agents.procurement_agent import ProcurementAgent


class ProcurementFlow:
    def __init__(self) -> None:
        self.agent = ProcurementAgent()

    def run(self, data: dict[str, Any]) -> dict[str, Any]:
        if not data.get("request_id"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="request_id is required")
        try:
            amount = float(data.get("amount"))
        except (TypeError, ValueError):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="amount must be numeric")
        if amount < 0:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="amount must be non-negative")
        if not data.get("vendor"):
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="vendor is required")
        normalized = {**data, "amount": amount}
        return self.agent.run(normalized)
