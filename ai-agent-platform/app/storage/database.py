import json
import sqlite3
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.config import get_settings


def _now() -> str:
    return datetime.now(UTC).isoformat()


def _connection() -> sqlite3.Connection:
    settings = get_settings()
    db_path = settings.app_db_path
    if db_path != ":memory:":
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def _json_dump(value: Any) -> str:
    return json.dumps(value, sort_keys=True, default=str, separators=(",", ":"))


def _json_load(value: str | None) -> Any:
    if not value:
        return None
    return json.loads(value)


def init_db() -> None:
    with _connection() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS decisions (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                request_id TEXT NOT NULL,
                agent TEXT NOT NULL,
                decision TEXT NOT NULL,
                status TEXT NOT NULL,
                policy_version TEXT,
                request_json TEXT NOT NULL,
                metrics_json TEXT NOT NULL,
                insights_json TEXT NOT NULL,
                context_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                created_at TEXT NOT NULL,
                request_id TEXT NOT NULL,
                event_type TEXT NOT NULL,
                actor TEXT NOT NULL,
                entity_type TEXT NOT NULL,
                entity_id TEXT NOT NULL,
                details_json TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS policy_versions (
                version TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                created_by TEXT NOT NULL,
                status TEXT NOT NULL,
                policies_json TEXT NOT NULL,
                notes TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS approvals (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                decision_id TEXT NOT NULL,
                actor TEXT NOT NULL,
                action TEXT NOT NULL,
                notes TEXT NOT NULL,
                resulting_status TEXT NOT NULL,
                FOREIGN KEY(decision_id) REFERENCES decisions(id)
            );
            """
        )


def append_audit_log(
    *,
    request_id: str,
    event_type: str,
    actor: str,
    entity_type: str,
    entity_id: str,
    details: dict[str, Any],
) -> dict[str, Any]:
    with _connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO audit_logs (
                created_at, request_id, event_type, actor, entity_type, entity_id, details_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (_now(), request_id, event_type, actor, entity_type, entity_id, _json_dump(details)),
        )
        audit_id = cursor.lastrowid
    return get_audit_log(int(audit_id))


def get_audit_log(audit_id: int) -> dict[str, Any]:
    with _connection() as conn:
        row = conn.execute("SELECT * FROM audit_logs WHERE id = ?", (audit_id,)).fetchone()
    if row is None:
        raise KeyError(audit_id)
    return _audit_row_to_dict(row)


def create_decision_record(
    *,
    request_id: str,
    agent: str,
    decision: str,
    status: str,
    policy_version: str | None,
    request_data: dict[str, Any],
    metrics: dict[str, Any],
    insights: dict[str, Any],
    context: dict[str, Any],
) -> dict[str, Any]:
    decision_id = f"dec_{uuid.uuid4().hex}"
    created_at = _now()
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO decisions (
                id, created_at, request_id, agent, decision, status, policy_version,
                request_json, metrics_json, insights_json, context_json
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                decision_id,
                created_at,
                request_id,
                agent,
                decision,
                status,
                policy_version,
                _json_dump(request_data),
                _json_dump(metrics),
                _json_dump(insights),
                _json_dump(context),
            ),
        )
    append_audit_log(
        request_id=request_id,
        event_type="decision.created",
        actor="system",
        entity_type="decision",
        entity_id=decision_id,
        details={"agent": agent, "decision": decision, "status": status, "policy_version": policy_version},
    )
    return get_decision(decision_id)


def get_decision(decision_id: str) -> dict[str, Any]:
    with _connection() as conn:
        row = conn.execute("SELECT * FROM decisions WHERE id = ?", (decision_id,)).fetchone()
    if row is None:
        raise KeyError(decision_id)
    return _decision_row_to_dict(row)


def list_decisions(limit: int = 50) -> list[dict[str, Any]]:
    safe_limit = max(1, min(limit, 200))
    with _connection() as conn:
        rows = conn.execute(
            "SELECT * FROM decisions ORDER BY created_at DESC LIMIT ?",
            (safe_limit,),
        ).fetchall()
    return [_decision_row_to_dict(row) for row in rows]


def update_decision_status(
    *,
    decision_id: str,
    status: str,
    request_id: str,
    actor: str,
    action: str,
    notes: str,
) -> dict[str, Any]:
    approval_id = f"app_{uuid.uuid4().hex}"
    created_at = _now()
    with _connection() as conn:
        existing = conn.execute("SELECT id FROM decisions WHERE id = ?", (decision_id,)).fetchone()
        if existing is None:
            raise KeyError(decision_id)
        conn.execute("UPDATE decisions SET status = ? WHERE id = ?", (status, decision_id))
        conn.execute(
            """
            INSERT INTO approvals (id, created_at, decision_id, actor, action, notes, resulting_status)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (approval_id, created_at, decision_id, actor, action, notes, status),
        )
    append_audit_log(
        request_id=request_id,
        event_type=f"decision.{action}",
        actor=actor,
        entity_type="decision",
        entity_id=decision_id,
        details={"approval_id": approval_id, "resulting_status": status, "notes": notes},
    )
    return {"approval_id": approval_id, "decision": get_decision(decision_id)}


def create_policy_version(
    *,
    version: str,
    created_by: str,
    policies: dict[str, Any],
    notes: str,
    request_id: str,
) -> dict[str, Any]:
    created_at = _now()
    with _connection() as conn:
        conn.execute(
            """
            INSERT INTO policy_versions (version, created_at, created_by, status, policies_json, notes)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (version, created_at, created_by, "draft", _json_dump(policies), notes),
        )
    append_audit_log(
        request_id=request_id,
        event_type="policy.version.created",
        actor=created_by,
        entity_type="policy_version",
        entity_id=version,
        details={"status": "draft", "notes": notes},
    )
    return get_policy_version(version)


def list_policy_versions() -> list[dict[str, Any]]:
    with _connection() as conn:
        rows = conn.execute("SELECT * FROM policy_versions ORDER BY created_at DESC").fetchall()
    return [_policy_row_to_dict(row) for row in rows]


def get_policy_version(version: str) -> dict[str, Any]:
    with _connection() as conn:
        row = conn.execute("SELECT * FROM policy_versions WHERE version = ?", (version,)).fetchone()
    if row is None:
        raise KeyError(version)
    return _policy_row_to_dict(row)


def _decision_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "request_id": row["request_id"],
        "agent": row["agent"],
        "decision": row["decision"],
        "status": row["status"],
        "policy_version": row["policy_version"],
        "request": _json_load(row["request_json"]),
        "metrics": _json_load(row["metrics_json"]),
        "insights": _json_load(row["insights_json"]),
        "context": _json_load(row["context_json"]),
    }


def _audit_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "request_id": row["request_id"],
        "event_type": row["event_type"],
        "actor": row["actor"],
        "entity_type": row["entity_type"],
        "entity_id": row["entity_id"],
        "details": _json_load(row["details_json"]),
    }


def _policy_row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "version": row["version"],
        "created_at": row["created_at"],
        "created_by": row["created_by"],
        "status": row["status"],
        "policies": _json_load(row["policies_json"]),
        "notes": row["notes"],
    }
