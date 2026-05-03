from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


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
    assert "insights" in body
