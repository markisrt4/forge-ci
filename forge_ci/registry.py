"""Read trusted repository activation policy."""

import tomllib
from pathlib import Path


def permits(path: Path, repository: str, branch: str, *, agent: bool = False) -> bool:
    """Return whether a repository and explicitly enabled branch are enabled."""
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        raise ValueError("Unsupported repository registry schema")
    repositories = config.get("repositories")
    if not isinstance(repositories, dict):
        raise TypeError("Invalid repository registry")
    entry = repositories.get(repository)
    if not isinstance(entry, dict):
        return False
    if agent:
        branches = entry.get("agent_branches", [])
        if not isinstance(branches, list) or not all(
            isinstance(item, str) for item in branches
        ):
            raise ValueError("Agent validation requires explicit branches")
        return branch in branches
    if entry.get("enabled") is not True:
        return False
    branches = entry.get("branches")
    if not isinstance(branches, list) or not all(
        isinstance(item, str) for item in branches
    ):
        raise ValueError("Enabled repository requires explicit branches")
    if "*" in branches:
        return branch not in {"main", "master"} and not branch.startswith("release/")
    return branch in branches or (
        "feature/*" in branches and branch.startswith("feature/") and len(branch) > 8
    )
