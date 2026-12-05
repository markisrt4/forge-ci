"""Evaluate trusted automatic validation policy."""

from pathlib import Path

from forge_ci.registry import repository_entry


def permits_push(path: Path, repository: str, branch: str, default: str) -> bool:
    """Allow only explicitly enabled push triggers."""
    try:
        entry = repository_entry(path, repository)
    except ValueError:
        return False
    if entry.get("enabled") is not True:
        return False
    key = "default_branch_push" if branch == default else "feature_push"
    return entry.get(key, branch == default) is True
