"""Exercise durable push reservation and rejection handling."""

import sqlite3
from concurrent.futures import ThreadPoolExecutor

import pytest

from forge_ci.push_reservations import matching_run, release_rejected, reserve


@pytest.fixture
def database(tmp_path):
    """Initialize the same unique revision key used by the listener."""
    path = tmp_path / "push.sqlite3"
    with sqlite3.connect(path) as db:
        db.execute(
            "CREATE TABLE push_revisions (repository TEXT, branch TEXT, sha TEXT, "
            "stamp INTEGER, PRIMARY KEY (repository, branch, sha))"
        )
    return path


def test_concurrent_deliveries(database):
    """Only one concurrent delivery can reserve a revision."""

    def submit(_):
        with sqlite3.connect(database) as db:
            return reserve(db, "example/repo", "main", "a" * 40)

    with ThreadPoolExecutor(max_workers=4) as pool:
        assert sum(pool.map(submit, range(8))) == 1


def test_restart_and_successive_revisions(database):
    """Reservations survive reopening and do not block new revisions."""
    with sqlite3.connect(database) as db:
        assert reserve(db, "example/repo", "main", "a" * 40)
    with sqlite3.connect(database) as db:
        assert not reserve(db, "example/repo", "main", "a" * 40)
        assert reserve(db, "example/repo", "main", "b" * 40)
        assert reserve(db, "example/repo", "other", "a" * 40)


@pytest.mark.parametrize("status", [400, 401, 403, 404, 422, 429, 500, 502, 503])
def test_rejection_retry_policy(database, status):
    """Only definite rejection permits a fresh dispatch."""
    key = ("example/repo", "main", "a" * 40)
    with sqlite3.connect(database) as db:
        assert reserve(db, *key)
        retry = status < 500
        assert release_rejected(db, *key, status) is retry
        assert reserve(db, *key) is retry


def test_reconciliation_requires_unique_exact_title():
    """Never mistake another revision or request for an accepted dispatch."""
    title = "Forge CI / repo / main / sha / correlation"
    match = {"display_title": title}
    assert matching_run([match, {"display_title": title + "-other"}], title)
    assert not matching_run([], title)
    assert not matching_run([match, match], title)
    assert not matching_run([{"display_title": title + "-other"}], title)
