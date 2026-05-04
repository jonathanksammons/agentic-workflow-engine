from app.simulation.engine import run_simulation


def test_simulation_is_deterministic():
    payload = {"role": "finance", "system": "erp", "data_sensitivity": "financial"}
    first = run_simulation("access_control", payload)
    second = run_simulation("access_control", payload)
    assert first == second


def test_simulation_bounds():
    result = run_simulation("onboarding", {"role": "engineer", "employment_type": "employee"})
    assert 0 <= result["risk_score"] <= 1
    assert 0 <= result["confidence"] <= 1
    assert set(result["factors"]) == {"role_sensitivity", "data_sensitivity", "policy_strictness"}


def test_new_workflow_scenarios_are_supported():
    procurement = run_simulation("procurement", {"amount": 50000, "vendor_risk": "unknown"})
    incident = run_simulation("incident_response", {"severity": "critical", "system": "production"})
    assert procurement["risk_score"] >= 0
    assert incident["risk_score"] >= procurement["risk_score"]
