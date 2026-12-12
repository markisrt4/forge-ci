"""Verify durable audit dispatch reservation contracts."""

import sqlite3

import pytest

from forge_audit.authorization import AuditRequest
from forge_audit.dispatch import reserve
from forge_core.persistence import ExecutionKey
from forge_core.sqlite_store import SQLiteExecutionStore


def test_reservation() -> None:
    """Duplicate requests reuse a correlation without crossing scopes."""
    with sqlite3.connect(":memory:") as db:
        store = SQLiteExecutionStore(db)
        request = AuditRequest(1, 2, "a" * 40, "full")
        correlation, created = reserve(store, request)
        assert created
        assert reserve(store, request) == (correlation, False)
        assert reserve(store, AuditRequest(1, 2, "a" * 40, "history"))[1]
        assert reserve(store, AuditRequest(3, 2, "a" * 40, "full"))[1]
        assert store.receipt(correlation) is None
        store.record_run(correlation, 123)
        store.record_run(correlation, 123)
        assert store.receipt(correlation) == 123
        with pytest.raises(ValueError):
            store.record_run(correlation, 456)


def test_distinct_base_revisions() -> None:
    """Different base revisions must not share an incremental reservation."""
    with sqlite3.connect(":memory:") as db:
        store = SQLiteExecutionStore(db)
        first = AuditRequest(1, 2, "a" * 40, "changed", "b" * 40)
        second = AuditRequest(1, 2, "a" * 40, "changed", "c" * 40)
        correlation, created = reserve(store, first)
        assert created
        assert reserve(store, first) == (correlation, False)
        other, created = reserve(store, second)
        assert created
        assert other != correlation


def test_capability_isolation() -> None:
    """Identical revisions in different capabilities reserve independently."""
    with sqlite3.connect(":memory:") as db:
        store = SQLiteExecutionStore(db)
        audit = ExecutionKey("audit", 1, 2, "a" * 40, "full")
        ci = ExecutionKey("ci", 1, 2, "a" * 40, "full")
        first, created = store.reserve(audit)
        assert created
        second, created = store.reserve(ci)
        assert created
        assert first != second
        assert store.reserve(audit) == (first, False)
