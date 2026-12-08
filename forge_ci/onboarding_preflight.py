"""Explicit credential probes for repository onboarding."""

import os
import re
import subprocess
from pathlib import Path


def preflight(
    root: Path, repository: str, revision: str, *, use_gh_auth: bool = False
) -> dict[str, bool]:
    """Probe SSH and effective status-write access using the supplied quality token."""
    from forge_ci.registry import valid_repository

    if not valid_repository(repository) or not re.fullmatch(r"[0-9a-f]{40}", revision):
        raise ValueError("Invalid repository or revision")
    token = os.environ.get("FORGE_QUALITY_TOKEN")
    if not token and not use_gh_auth:
        raise ValueError("Set FORGE_QUALITY_TOKEN for explicit credential preflight")
    environment = os.environ.copy()
    if use_gh_auth:
        environment.pop("GH_TOKEN", None)
        environment.pop("GITHUB_TOKEN", None)
    elif token:
        environment["GH_TOKEN"] = token
    environment.pop("GH_DEBUG", None)
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["GIT_SSH_COMMAND"] = "ssh -o BatchMode=yes -o StrictHostKeyChecking=yes"
    commands = {
        "repository_read": ["gh", "api", f"repos/{repository}"],
        "ssh_read": ["git", "ls-remote", f"git@github.com:{repository}.git", "HEAD"],
        "status_write": [
            "gh",
            "api",
            "--method",
            "POST",
            f"repos/{repository}/statuses/{revision}",
            "-f",
            "state=success",
            "-f",
            "context=Forge CI / credential preflight",
            "-f",
            "description=Credential probe only; not validation",
        ],
    }
    results: dict[str, bool] = {}
    for name, command in commands.items():
        try:
            results[name] = (
                subprocess.run(
                    command,
                    cwd=root,
                    env=environment,
                    check=False,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=30,
                ).returncode
                == 0
            )
        except (OSError, subprocess.TimeoutExpired):
            results[name] = False
    return results
