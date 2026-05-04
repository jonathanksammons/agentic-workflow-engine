from typing import Any

from fastapi import HTTPException, status

from app.storage.database import update_decision_status


class ApprovalFlow:
    def run(self, data: dict[str, Any], request_id: str) -> dict[str, Any]:
        action = data["action"]
        resulting_status = "approved" if action == "approve" else "rejected"
        try:
            return update_decision_status(
                decision_id=data["decision_id"],
                status=resulting_status,
                request_id=request_id,
                actor=data["actor"],
                action=action,
                notes=data.get("notes", ""),
            )
        except KeyError:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="decision not found")
