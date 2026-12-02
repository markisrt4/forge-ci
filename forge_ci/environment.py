"""Create and locate repository-specific quality environments."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path


def is_termux() -> bool:
    """Identify Android and Termux environments with platform-managed tools."""
    return (
        sys.platform == "android"
        or bool(os.environ.get("TERMUX_VERSION"))
        or os.environ.get("PREFIX", "").endswith("/com.termux/files/usr")
    )


def quality_python(root: Path) -> Path:
    """Return the interpreter path without resolving its virtualenv symlink."""
    directory = root / ".venv-quality"
    if directory.is_symlink():
        raise ValueError("Quality environment must not be a symlink")
    return directory / ("Scripts/python.exe" if os.name == "nt" else "bin/python")


def provision(root: Path) -> Path:
    """Create an isolated environment without replacing an existing one."""
    interpreter = quality_python(root)
    directory = root / ".venv-quality"
    if directory.exists():
        if not (directory / "pyvenv.cfg").is_file() or not interpreter.is_file():
            raise ValueError("Existing quality environment is incomplete")
    else:
        subprocess.run([sys.executable, "-m", "venv", str(directory)], check=True)
    return interpreter
