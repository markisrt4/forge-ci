"""Resolve registered repositories from a trusted local checkout directory."""

import re
import tomllib
from pathlib import Path


def repository_paths(registry: Path, checkout_root: Path) -> list[Path]:
    """Return registered checkout paths without cloning or executing source."""
    with registry.open("rb") as stream:
        data = tomllib.load(stream)
    repositories = data.get("repositories")
    if not isinstance(repositories, dict) or not repositories:
        raise ValueError("Invalid repository registry")
    root = checkout_root.resolve()
    paths = []
    for name in sorted(repositories):
        if not re.fullmatch(r"[A-Za-z0-9_.-]+", name) or name in (".", ".."):
            raise ValueError("Invalid repository name")
        path = root / name
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            raise ValueError("Unsafe checkout path")
        paths.append(path)
    return paths
