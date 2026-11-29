"""Python quality command adapter."""

import sys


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
