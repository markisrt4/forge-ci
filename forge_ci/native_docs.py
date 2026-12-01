"""Generate native documentation with Doxygen's own diagnostic engine."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from forge_ci.native_adapter import sources


def documentation(root: Path, roots: list[str], config: str) -> int:
    """Run Doxygen against tracked native sources with strict warnings."""
    path = root / config
    if path.resolve() != path or not path.is_relative_to(root) or not path.is_file():
        raise ValueError("Doxygen configuration must be a repository-local file")
    executable = shutil.which("doxygen")
    if executable is None:
        raise ValueError("doxygen is required")
    files = sources(root, roots)
    # Doxygen accepts quoted paths; reject characters that could inject directives.
    if any(
        any(char in str(file) for char in ('"', "\n", "\r", "\\")) for file in files
    ):
        raise ValueError("Unsupported Doxygen input path")
    inputs = " ".join(f'"{file}"' for file in files)
    settings = (
        path.read_text(encoding="utf-8")
        + "\n"
        + "\n".join(
            (
                f"INPUT = {inputs}",
                "EXTRACT_ALL = NO",
                "WARNINGS = YES",
                "WARN_IF_UNDOCUMENTED = YES",
                "WARN_IF_DOC_ERROR = YES",
                "WARN_NO_PARAMDOC = YES",
                "WARN_AS_ERROR = YES",
            )
        )
        + "\n"
    )
    return subprocess.run(
        [executable, "-"], input=settings, text=True, cwd=root, check=False
    ).returncode
