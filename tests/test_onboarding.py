"""Test read-only onboarding discovery."""

import json
from pathlib import Path

from pytest import MonkeyPatch

from forge_ci import onboarding


def test_inspect(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Detect Python without executing repository code."""
    responses = iter(
        [
            json.dumps({"default_branch": "main", "private": False}),
            "a" * 40,
            json.dumps([{"name": "pyproject.toml"}, {"name": ".github"}]),
            json.dumps({"tree": [], "truncated": False}),
            "[project]\nname = \"library\"\n",
        ]
    )
    monkeypatch.setattr(onboarding, "capture", lambda *args: next(responses))
    plan = onboarding.inspect(tmp_path, "example/library")
    assert plan["quality_extras"] == []
    assert plan["language"] == "python"
    assert plan["revision"] == "a" * 40
    assert plan["existing_workflows"] is True
    assert plan["certified"] is False


def test_nested_mixed(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Recognize a nested native project alongside Python."""
    responses = iter(
        [
            json.dumps({"default_branch": "main", "private": False}),
            "a" * 40,
            json.dumps([{"name": "pyproject.toml"}]),
            json.dumps(
                {
                    "tree": [
                        {"path": "apps/map/CMakeLists.txt", "type": "blob"},
                        {"path": "apps/map/main.cpp", "type": "blob"},
                    ],
                    "truncated": False,
                }
            ),
            '[project.optional-dependencies]\ndev = ["pytest"]\n',
        ]
    )
    monkeypatch.setattr(onboarding, "capture", lambda *args: next(responses))
    plan = onboarding.inspect(tmp_path, "example/library")
    assert plan["quality_extras"] == ["dev"]
    assert plan["language"] == "mixed"
    assert plan["cmake_projects"] == ["apps/map/CMakeLists.txt"]
