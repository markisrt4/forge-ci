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
        ]
    )
    monkeypatch.setattr(onboarding, "capture", lambda *args: next(responses))
    plan = onboarding.inspect(tmp_path, "example/library")
    assert plan["language"] == "python"
    assert plan["revision"] == "a" * 40
    assert plan["existing_workflows"] is True
    assert plan["certified"] is False
