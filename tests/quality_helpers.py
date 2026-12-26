"""Shared test-only entry points for post-qualification CLI integration."""

import subprocess
import sys
from pathlib import Path


def qualified_command(root: Path, *arguments: str) -> list[str]:
    """Exercise real stages after the separately tested environment gate."""
    if not (root / ".git").exists():
        subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    return [
        sys.executable,
        "-I",
        "-c",
        "from forge_ci.cli import main; raise SystemExit(main(_environment_checked=True))",
        "--repo",
        str(root),
        *arguments,
    ]
