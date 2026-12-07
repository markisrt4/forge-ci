"""Exercise explicit credential probes without network access."""

import subprocess
from pathlib import Path

from pytest import MonkeyPatch

from forge_ci.onboarding_preflight import preflight


def test_preflight(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Report status permission failure independently of SSH access."""
    monkeypatch.setenv("FORGE_QUALITY_TOKEN", "fixture")
    calls: list[list[str]] = []

    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        calls.append(command)
        return subprocess.CompletedProcess(command, int("--method" in command))

    monkeypatch.setattr(subprocess, "run", run)
    assert preflight(tmp_path, "example/library", "a" * 40) == {
        "repository_read": True,
        "ssh_read": True,
        "status_write": False,
    }
    assert "fixture" not in str(calls)
