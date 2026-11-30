"""Regression tests for independent VPS job scheduling."""

import importlib.util
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location(
    "job_queue", Path(__file__).resolve().parents[1] / "webhook/job_queue.py"
)
assert spec is not None and spec.loader is not None
queue = importlib.util.module_from_spec(spec)
spec.loader.exec_module(queue)


def test_queue_persistence_and_exclusive_claim(tmp_path: Path) -> None:
    path = tmp_path / "jobs.sqlite3"
    first = queue.connect(path)
    second = queue.connect(path)
    revision = "a" * 40
    job = queue.enqueue(first, "OpenRoadCode", "master", revision)
    assert queue.enqueue(second, "OpenRoadCode", "master", revision) == job
    next_job = queue.enqueue(second, "libSDRForge", "main", revision)
    assert queue.claim(first) == (job, "OpenRoadCode", "master", revision)
    assert queue.claim(second) is None
    first.close()
    queue.finish(second, job, "success")
    assert queue.claim(second) == (next_job, "libSDRForge", "main", revision)
    queue.finish(second, next_job, "failure")
    assert queue.claim(second) is None
    second.close()


def test_queue_rejects_invalid_requests(tmp_path: Path) -> None:
    db = queue.connect(tmp_path / "jobs.sqlite3")
    with pytest.raises(ValueError):
        queue.enqueue(db, "unknown", "main", "a" * 40)
    with pytest.raises(ValueError):
        queue.enqueue(db, "OpenRoadCode", "main", "HEAD")
    with pytest.raises(ValueError):
        queue.enqueue(db, "OpenRoadCode", "bad branch", "a" * 40)
    with pytest.raises(ValueError):
        queue.finish(db, 1, "success")
    db.close()
