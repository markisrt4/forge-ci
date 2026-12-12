"""Verify durable audit dispatch reservation contracts."""

import sqlite3

import pytest

from forge_audit.authorization import AuditRequest
from forge_audit.dispatch import initialize, receipt, record_run, reserve


def test_reservation() -> None:
    """Duplicate requests reuse a correlation without crossing scopes."""
    with sqlite3.connect(":memory:") as db:
        initialize(db)
        request = AuditRequest(1, 2, "a" * 40, "full")
        correlation, created = reserve(db, request)
        assert created
        assert reserve(db, request) == (correlation, False)
        assert reserve(db, AuditRequest(1, 2, "a" * 40, "history"))[1]
        assert reserve(db, AuditRequest(3, 2, "a" * 40, "full"))[1]
        assert receipt(db, correlation) is None
        record_run(db, correlation, 123)
        record_run(db, correlation, 123)
        assert receipt(db, correlation) == 123
        with pytest.raises(ValueError):
            record_run(db, correlation, 456)


def test_distinct_base_revisions() -> None:
    """Different base revisions must not share an incremental reservation."""
    with sqlite3.connect(":memory:") as db:
        initialize(db)
        first = AuditRequest(1, 2, "a" * 40, "changed", "b" * 40)
        second = AuditRequest(1, 2, "a" * 40, "changed", "c" * 40)
        correlation, created = reserve(db, first)
        assert created
        assert reserve(db, first) == (correlation, False)
        other, created = reserve(db, second)
        assert created
        assert other != correlation
