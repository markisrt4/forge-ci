"""Persist audit dispatch reservations independently of CI validation."""

import sqlite3
import uuid

from forge_audit.authorization import AuditRequest


def initialize(db: sqlite3.Connection) -> None:
    """Create the durable audit reservation table."""
    with db:
        db.execute(
            "CREATE TABLE IF NOT EXISTS audit_runs ("
            "installation_id INTEGER NOT NULL, repository_id INTEGER NOT NULL, "
            "sha TEXT NOT NULL, scope TEXT NOT NULL, request_id TEXT NOT NULL UNIQUE, "
            "run_id INTEGER, PRIMARY KEY (installation_id, repository_id, sha, scope))"
        )


def reserve(db: sqlite3.Connection, request: AuditRequest) -> tuple[str, bool]:
    """Reserve one authorized revision and scope before external submission."""
    key = (request.installation_id, request.repository_id, request.sha, request.scope)
    correlation = str(uuid.uuid4())
    with db:
        inserted = db.execute(
            "INSERT OR IGNORE INTO audit_runs VALUES (?, ?, ?, ?, ?, NULL)",
            (*key, correlation),
        ).rowcount
        row = db.execute(
            "SELECT request_id FROM audit_runs WHERE installation_id=? "
            "AND repository_id=? AND sha=? AND scope=?",
            key,
        ).fetchone()
    if row is None:
        raise RuntimeError("Audit reservation unavailable")
    return str(row[0]), inserted == 1


def record_run(db: sqlite3.Connection, correlation: str, run_id: int) -> None:
    """Persist an exact workflow receipt without replacing a previous receipt."""
    if run_id <= 0:
        raise ValueError("Invalid audit run ID")
    with db:
        changed = db.execute(
            "UPDATE audit_runs SET run_id=? WHERE request_id=? "
            "AND (run_id IS NULL OR run_id=?)",
            (run_id, correlation, run_id),
        ).rowcount
        if changed != 1:
            raise ValueError("Unknown or conflicting audit receipt")


def receipt(db: sqlite3.Connection, correlation: str) -> int | None:
    """Return the recorded workflow ID, if submission has been confirmed."""
    row = db.execute(
        "SELECT run_id FROM audit_runs WHERE request_id=?", (correlation,)
    ).fetchone()
    if row is None:
        raise ValueError("Unknown audit reservation")
    return None if row[0] is None else int(row[0])
