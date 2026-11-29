"""Run shared Python quality gates in an existing project environment."""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import shutil
import tempfile
import tomllib
from pathlib import Path


def commands(action: str, *, android: bool) -> list[list[str]]:
    """Return argument vectors for a supported Python quality action."""
    typing = [sys.executable, "-m", "mypy", "--no-incremental"]
    if android:
        typing.append("--no-native-parser")
    checks = [["ruff", "check", "."], ["ruff", "format", "--check", "."]]
    tests = [sys.executable, "-m", "pytest"]
    return {
        "check": checks,
        "format": [["ruff", "format", "."]],
        "fix": [
            ["ruff", "check", "--fix", "--no-unsafe-fixes", "."],
            ["ruff", "format", "."],
        ],
        "types": [typing],
        "test": [tests],
        "build": [[sys.executable, "-m", "build"]],
        "validate": [*checks, typing, tests],
    }[action]


def main() -> int:
    """Execute a configured repository's quality gates."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument(
        "action",
        choices=("check", "format", "fix", "types", "test", "build", "validate"),
    )
    args = parser.parse_args()
    root = args.repo.resolve()
    try:
        with (root / "forge-ci.toml").open("rb") as stream:
            config = tomllib.load(stream)
        if config != {"schema_version": 1, "language": "python"}:
            parser.error("Expected schema_version = 1 and language = 'python'")
        if not (root / "pyproject.toml").is_file():
            parser.error("Repository must contain pyproject.toml")
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    android = sys.platform == "android" or bool(os.environ.get("TERMUX_VERSION"))
    status = 0
    clipboard = shutil.which("termux-clipboard-set") if android else None
    with tempfile.TemporaryFile() as log:
        for command in commands(args.action, android=android):
            print("+ " + " ".join(command), flush=True)
            try:
                with subprocess.Popen(
                    command,
                    cwd=root,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                ) as process:
                    assert process.stdout is not None
                    for line in process.stdout:
                        sys.stdout.buffer.write(line)
                        sys.stdout.buffer.flush()
                        log.write(line)
                    if process.wait():
                        status = 1
            except OSError as exc:
                message = str(exc)
                print(message, file=sys.stderr)
                log.write((message + "\n").encode())
                status = 1
        if status and clipboard:
            log.seek(0)
            try:
                subprocess.run([clipboard], stdin=log, timeout=5, check=False)
            except (OSError, subprocess.TimeoutExpired):
                pass
    return status
