"""Verify category-specific colocated test discovery."""

from pathlib import Path

import pytest

from forge_ci.test_discovery import discover


def test_suite_categories(tmp_path: Path) -> None:
    for directory in (
        "app/unit_test",
        "app/integration_test",
        ".venv-quality/unit_test",
    ):
        target = tmp_path / directory
        target.mkdir(parents=True)
        (target / "test_example.py").touch()
    assert discover(tmp_path, "unit") == ["app/unit_test"]
    assert discover(tmp_path, "integration") == ["app/integration_test"]
    assert discover(tmp_path, "all") == ["app/integration_test", "app/unit_test"]
    assert discover(tmp_path) == discover(tmp_path, "all")


def test_unknown_suite(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="Unknown test suite"):
        discover(tmp_path, "hardware")
