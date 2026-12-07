"""Check Git whitespace in the current revision and tracked working changes."""

import subprocess
from pathlib import Path


def check(root: Path) -> int:
    """Check committed, staged and unstaged changes without modifying the tree."""
    commands = (
        ["git", "show", "--format=", "--check", "HEAD"],
        ["git", "diff", "--cached", "--check"],
        ["git", "diff", "--check"],
    )
    status = 0
    for command in commands:
        if subprocess.run(command, cwd=root, check=False).returncode:
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(check(Path.cwd()))
