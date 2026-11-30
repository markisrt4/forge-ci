"""Run independent validation jobs using a trusted execution entry point."""

import argparse
import subprocess
import time
from pathlib import Path

from job_queue import claim, connect, finish, recover_interrupted
from worker_lock import worker_lock


def run_job(
    executor: Path, logs: Path, job: tuple[int, str, str, str]
) -> str:
    """Execute one exact-revision request and retain its output."""
    job_id, repository, branch, revision = job
    with (logs / f"{job_id}.log").open("xb") as output:
        try:
            result = subprocess.run(
                [str(executor), repository, branch, revision],
                stdin=subprocess.DEVNULL,
                stdout=output,
                stderr=subprocess.STDOUT,
                timeout=7200,
                check=False,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            output.write(f"Worker infrastructure error: {exc}\n".encode())
            return "error"
    return {0: "success", 1: "failure", 3: "superseded"}.get(
        result.returncode, "error"
    )


def main() -> None:
    """Hold the lifecycle lock and process durable requests sequentially."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--executor", type=Path, required=True)
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    state = args.state.resolve()
    executor = args.executor.resolve(strict=True)
    logs = state / "logs"
    logs.mkdir(mode=0o700, parents=True, exist_ok=True)
    with worker_lock(state / "worker.lock"):
        db = connect(state / "jobs.sqlite3")
        try:
            recover_interrupted(db)
            while True:
                job = claim(db)
                if job is not None:
                    try:
                        outcome = run_job(executor, logs, job)
                    except OSError:
                        outcome = "error"
                    finish(db, job[0], outcome)
                if args.once:
                    break
                if job is None:
                    time.sleep(2)
        finally:
            db.close()


if __name__ == "__main__":
    main()
