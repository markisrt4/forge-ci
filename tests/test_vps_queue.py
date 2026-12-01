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


def test_interrupted_job_recovery(tmp_path: Path) -> None:
    db = queue.connect(tmp_path / "jobs.sqlite3")
    job = queue.enqueue(db, "OpenRoadCode", "master", "a" * 40)
    next_job = queue.enqueue(db, "OpenRoadCode", "master", "b" * 40)
    assert queue.claim(db) == (job, "OpenRoadCode", "master", "a" * 40)
    assert queue.recover_interrupted(db) == 1
    assert queue.recover_interrupted(db) == 0
    assert queue.claim(db) == (next_job, "OpenRoadCode", "master", "b" * 40)
    db.close()


def test_worker_lock_excludes_second_owner(tmp_path: Path) -> None:
    lock_spec = importlib.util.spec_from_file_location(
        "worker_lock", Path(__file__).resolve().parents[1] / "webhook/worker_lock.py"
    )
    assert lock_spec is not None and lock_spec.loader is not None
    module = importlib.util.module_from_spec(lock_spec)
    lock_spec.loader.exec_module(module)
    path = tmp_path / "worker.lock"
    with (
        module.worker_lock(path),
        pytest.raises(BlockingIOError),
        module.worker_lock(path),
    ):
        pytest.fail("Second worker acquired the lock")
    with module.worker_lock(path):
        assert path.is_file()


def test_forge_ci_self_validation(tmp_path: Path) -> None:
    db = queue.connect(tmp_path / "jobs.sqlite3")
    revision = "c" * 40
    job = queue.enqueue(db, "forge-ci", "main", revision)
    assert queue.claim(db) == (job, "forge-ci", "main", revision)
    queue.finish(db, job, "success")
    db.close()


def test_retry_preserves_logs_and_rejects_duplicate(tmp_path: Path) -> None:
    db = queue.connect(tmp_path / "jobs.sqlite3")
    other = queue.connect(tmp_path / "jobs.sqlite3")
    job = queue.enqueue(db, "forge-ci", "main", "d" * 40)
    assert queue.claim(db) is not None
    with pytest.raises(ValueError):
        queue.retry(other, tmp_path, job)
    queue.finish(db, job, "error")
    log = tmp_path / f"{job}.log"
    log.write_text("first failure")
    queue.retry(other, tmp_path, job)
    with pytest.raises(ValueError):
        queue.retry(db, tmp_path, job)
    assert (tmp_path / f"{job}-attempt-1.log").read_text() == "first failure"
    assert queue.claim(db) is not None
    queue.finish(db, job, "error")
    log.write_text("second failure")
    queue.retry(other, tmp_path, job)
    assert (tmp_path / f"{job}-attempt-2.log").read_text() == "second failure"
    assert not log.exists()
    db.close()
    other.close()
