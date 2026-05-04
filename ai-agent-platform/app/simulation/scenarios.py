ROLE_SENSITIVITY = {
    "intern": 0.18,
    "contractor": 0.45,
    "employee": 0.34,
    "manager": 0.52,
    "executive": 0.76,
    "engineer": 0.48,
    "finance": 0.68,
    "hr": 0.62,
    "admin": 0.9,
}

DATA_SENSITIVITY = {
    "public": 0.1,
    "internal": 0.35,
    "confidential": 0.68,
    "restricted": 0.86,
    "high": 0.82,
    "financial": 0.78,
    "pii": 0.84,
}

SYSTEM_SENSITIVITY = {
    "email": 0.24,
    "document_management": 0.36,
    "source_control": 0.58,
    "ci_cd": 0.66,
    "crm": 0.44,
    "erp": 0.72,
    "financial_reporting": 0.82,
    "production": 0.88,
    "admin_console": 0.92,
    "vendor_management": 0.54,
    "incident_response": 0.78,
    "security_monitoring": 0.74,
}

VENDOR_RISK = {
    "low": 0.18,
    "medium": 0.48,
    "high": 0.82,
    "unknown": 0.7,
}

INCIDENT_SEVERITY = {
    "low": 0.2,
    "medium": 0.5,
    "high": 0.78,
    "critical": 0.94,
}
