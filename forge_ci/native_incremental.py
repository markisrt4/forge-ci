"""Conservative incremental native validation policy."""

from pathlib import PurePosixPath
from collections.abc import Sequence


def requires_full_gate(paths: Sequence[str]) -> bool:
    """Require full validation unless every changed path is prose documentation."""
    if not paths:
        return True
    for name in paths:
        path = PurePosixPath(name)
        if path.is_absolute() or ".." in path.parts or not path.parts:
            return True
        if path.suffix.lower() not in {".md", ".rst"}:
            return True
        if path.parts[0] != "docs" and name not in {"README.md", "CHANGELOG.md"}:
            return True
    return False
