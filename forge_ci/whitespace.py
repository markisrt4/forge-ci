"""Check Git whitespace in the current revision and tracked working changes."""

import subprocess
from pathlib import Path


def check(root: Path) -> int:
    """Check committed, staged and unstaged changes without modifying the tree."""
    head = subprocess.run(
        ["git", "rev-parse", "--verify", "--quiet", "HEAD"],
        cwd=root,
        check=False,
        capture_output=True,
    )
    commands = [
        ["git", "diff", "--cached", "--check"],
        ["git", "diff", "--check"],
    ]
    if head.returncode == 0:
        commands.insert(0, ["git", "show", "--format=", "--check", "HEAD"])
    status = 0
    for command in commands:
        if subprocess.run(command, cwd=root, check=False).returncode:
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(check(Path.cwd()))
