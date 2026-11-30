"""Regression checks for incremental typing publication."""

from pathlib import Path
import subprocess

import pytest

from forge_ci.types_fix import improved, tracked_changes


def test_improvement() -> None:
    before = "a.py:1: error: Missing annotation [no-untyped-def]\nFound 1 error in 1 file (checked 2 source files)\n"
    assert improved(before, "Success: no issues found in 2 source files\n")
    assert not improved(before, "Success: no issues found in 1 source file\n")
    assert not improved(before, before)


def test_new_diagnostic() -> None:
    before = (
        "a.py:1: error: First\na.py:2: error: Second\n"
        "Found 2 errors in 1 file (checked 2 source files)\n"
    )
    after = "a.py:1: error: Third\nFound 1 error in 1 file (checked 2 source files)\n"
    assert not improved(before, after)


def test_incomplete_log() -> None:
    with pytest.raises(ValueError):
        improved("", "")


def test_tracked_changes(tmp_path: Path) -> None:
    def git(*args: str) -> None:
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init")
    git("config", "user.name", "Test")
    git("config", "user.email", "test@example.com")
    source = tmp_path / "source.py"
    source.write_text("x = 1\n")
    git("add", "source.py")
    git("commit", "-m", "Initial")
    (tmp_path / "untracked.py").write_text("x = 2\n")
    assert tracked_changes(tmp_path) == []
    source.write_text("x = 3\n")
    assert tracked_changes(tmp_path) == ["source.py"]
    git("add", "source.py")
    with pytest.raises(ValueError):
        tracked_changes(tmp_path)
