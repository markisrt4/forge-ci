"""Read trusted repository activation policy."""

import re
import tomllib
from pathlib import Path


def permits(path: Path, repository: str, branch: str) -> bool:
    """Return whether a repository and explicitly enabled branch are enabled."""
    with path.open("rb") as stream:
        config = tomllib.load(stream)
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        raise ValueError("Unsupported repository registry schema")
    repositories = config.get("repositories")
    if not isinstance(repositories, dict):
        raise TypeError("Invalid repository registry")
    entry = repositories.get(repository)
    if not isinstance(entry, dict) or entry.get("enabled") is not True:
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


def valid_repository(repository: str) -> bool:
    """Check that a value can identify exactly one GitHub repository."""
    owner, separator, name = repository.partition("/")
    return (
        bool(separator)
        and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]{0,38}", owner) is not None
        and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", name) is not None
        and name not in {".", ".."}
    )
