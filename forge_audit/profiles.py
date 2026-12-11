"""Resolve explicitly trusted repository-specific audit policies."""

import re
from pathlib import Path

from forge_audit.policy import Policy, load_policy


def repository_policy(directory: Path, root: Path) -> Policy:
    """Require a separate policy for each registered checkout."""
    directory = directory.resolve(strict=True)
    if not directory.is_dir() or directory.is_relative_to(root.resolve()):
        raise ValueError("Policy directory must be outside scanned checkout")
    name = root.name
    if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".", ".."):
        raise ValueError("Invalid repository profile name")
    path = directory / (name + ".toml")
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe repository profile")
    return load_policy(path)
