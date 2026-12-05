"""Persist webhook revision reservations independently of HTTP handling."""

import sqlite3


def reserve(db: sqlite3.Connection, repository: str, branch: str, sha: str) -> bool:
    """Atomically reserve one revision across deliveries and processes."""
    with db:
        return bool(
            db.execute(
                "INSERT OR IGNORE INTO push_revisions VALUES (?, ?, ?, unixepoch())",
                (repository, branch, sha),
            ).rowcount
        )


def release_rejected(
    db: sqlite3.Connection, repository: str, branch: str, sha: str, status: int
) -> bool:
    """Release only requests definitively rejected by GitHub."""
    if status not in {400, 401, 403, 404, 422, 429}:
        return False
    with db:
        db.execute(
            "DELETE FROM push_revisions WHERE repository=? AND branch=? AND sha=?",
            (repository, branch, sha),
        )
    return True


def matching_run(runs: list[dict[str, object]], title: str) -> bool:
    """Recognize only a unique workflow run with the exact correlation title."""
    return sum(run.get("display_title") == title for run in runs) == 1
