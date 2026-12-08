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


def test_developer_diagnostics(tmp_path: Path, monkeypatch: MonkeyPatch) -> None:
    """Use CLI credentials and never expose raw probe output."""
    monkeypatch.delenv("FORGE_QUALITY_TOKEN", raising=False)
    monkeypatch.setenv("GH_TOKEN", "secret-fixture")
    monkeypatch.setenv("GITHUB_TOKEN", "secret-fixture")

    def run(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        environment = kwargs["env"]
        assert isinstance(environment, dict)
        assert "GH_TOKEN" not in environment
        assert "GITHUB_TOKEN" not in environment
        failed = command[0] == "git"
        return subprocess.CompletedProcess(
            command, int(failed), stderr="Permission denied (publickey) secret-fixture"
        )

    monkeypatch.setattr(subprocess, "run", run)
    diagnostics: dict[str, str] = {}
    result = preflight(
        tmp_path,
        "example/library",
        "a" * 40,
        use_gh_auth=True,
        diagnostics=diagnostics,
    )
    assert not result["ssh_read"]
    assert "ssh-add" in diagnostics["ssh_read"]
    assert "secret-fixture" not in str(diagnostics)
