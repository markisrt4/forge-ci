"""Regression tests for the shared Python command adapter."""

import sys

from forge_ci.cli import commands


def test_validation_is_read_only() -> None:
    assert commands("validate", android=False) == [
        ["ruff", "check", "."],
        ["ruff", "format", "--check", "."],
        [sys.executable, "-m", "mypy", "--no-incremental"],
        [sys.executable, "-m", "pytest"],
    ]


def test_safe_fixes() -> None:
    assert commands("fix", android=False) == [
        ["ruff", "check", "--fix", "--no-unsafe-fixes", "."],
        ["ruff", "format", "."],
    ]


def test_android_typing() -> None:
    assert commands("types", android=True)[0][-1] == "--no-native-parser"
