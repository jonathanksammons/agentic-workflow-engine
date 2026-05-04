import os
import uuid

os.environ["APP_DB_PATH"] = "data/test-platform.db"
os.environ["RATE_LIMIT_BACKEND"] = "memory"
os.environ["USE_MOCK_LLM"] = "true"

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ui_is_served():
    response = client.get("/ui")
    assert response.status_code == 200
    assert "AI Agent Platform" in response.text


def test_access_agent_denies_contractor_finance():
    response = client.post(
        "/run-agent",
        json={
            "agent": "access",
            "data": {
                "user_id": "u-123",
                "employment_type": "contractor",
                "system": "financial",
                "system_category": "financial",
                "data_sensitivity": "financial",
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "deny"
    assert body["status"] == "completed"
    assert body["decision_id"].startswith("dec_")
    assert body["request_id"].startswith("req_")
    assert "insights" in body

    stored = client.get(f"/decisions/{body['decision_id']}")
    assert stored.status_code == 200
    assert stored.json()["decision"] == "deny"


def test_procurement_agent_requires_approval_and_can_be_approved():
    response = client.post(
        "/run-agent",
        json={
            "agent": "procurement",
            "data": {
                "request_id": "po-123",
                "vendor": "Example Vendor",
                "vendor_risk": "unknown",
                "amount": 50000,
                "data_sensitivity": "internal",
            },
        },
    )
    assert response.status_code == 200
    body = response.json()
    assert body["decision"] == "approval_required"
    assert body["status"] == "pending_approval"

    approval = client.post(
        "/approvals",
        json={
            "decision_id": body["decision_id"],
            "actor": "manager@example.com",
            "action": "approve",
            "notes": "Budget owner approved.",
        },
    )
    assert approval.status_code == 200
    assert approval.json()["decision"]["status"] == "approved"


def test_policy_version_can_be_created():
    version = f"test-{uuid.uuid4().hex}"
    response = client.post(
        "/policies/versions",
        json={
            "version": version,
            "created_by": "policy-admin@example.com",
            "policies": {"rules": [{"id": "test_rule", "effect": "approval_required"}]},
            "notes": "Test policy draft.",
        },
    )
    assert response.status_code == 200
    assert response.json()["version"] == version

    policies = client.get("/policies")
    assert policies.status_code == 200
    assert "active" in policies.json()
