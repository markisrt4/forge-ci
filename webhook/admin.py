"""Administer the independent validation queue as its service account."""

import argparse
import time
from pathlib import Path

from job_queue import connect, enqueue
from worker_lock import worker_lock


def main() -> int:
    """Submit, inspect, retry or watch an independent job."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--state", type=Path, required=True)
    commands = parser.add_subparsers(dest="command", required=True)
    submit = commands.add_parser("submit")
    submit.add_argument("repository")
    submit.add_argument("branch")
    submit.add_argument("revision")
    for command in ("status", "retry", "watch"):
        action = commands.add_parser(command)
        action.add_argument("job", type=int)
        if command == "watch":
            action.add_argument("--timeout", type=int, default=7500)
    args = parser.parse_args()
    state = args.state.resolve(strict=True)
    db = connect(state / "jobs.sqlite3")
    try:
        if args.command == "submit":
            print(enqueue(db, args.repository, args.branch, args.revision))
            return 0
        job = args.job
        if args.command == "retry":
            with worker_lock(state / "worker.lock"):
                row = db.execute("SELECT state FROM jobs WHERE id=?", (job,)).fetchone()
                if row != ("error",):
                    parser.error("Only infrastructure errors may be retried")
                logs = state / "logs"
                log = logs / f"{job}.log"
                attempt = 1
                while (logs / f"{job}-attempt-{attempt}.log").exists():
                    attempt += 1
                if log.exists():
                    log.rename(logs / f"{job}-attempt-{attempt}.log")
                db.execute("UPDATE jobs SET state='queued' WHERE id=?", (job,))
            print(f"Job {job} requeued")
            return 0
        deadline = time.monotonic() + getattr(args, "timeout", 0)
        previous = None
        while True:
            row = db.execute("SELECT state FROM jobs WHERE id=?", (job,)).fetchone()
            if row is None:
                parser.error("Unknown job")
            status = str(row[0])
            if status != previous:
                print(f"Job {job}: {status}", flush=True)
                previous = status
            if args.command == "status":
                return 0
            if status not in {"queued", "running"}:
                log = state / "logs" / f"{job}.log"
                if log.is_file():
                    with log.open(errors="replace") as stream:
                        for line in stream:
                            print(line, end="")
                return {"success": 0, "failure": 1, "superseded": 3}.get(status, 2)
            if time.monotonic() >= deadline:
                print("Watch timed out; job remains queued or running")
                return 2
            time.sleep(2)
    finally:
        db.close()


if __name__ == "__main__":
    raise SystemExit(main())
