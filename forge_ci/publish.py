"""Publish deterministic corrections from a clean tracked checkout."""

import os
import subprocess
import sys
from pathlib import Path


def git(root: Path, *args: str) -> bytes:
    """Run Git without shell interpretation."""
    return subprocess.check_output(["git", *args], cwd=root)


def identity(root: Path) -> tuple[bytes, bytes, bytes]:
    """Capture branch, revision and upstream."""
    return (
        git(root, "symbolic-ref", "HEAD").strip(),
        git(root, "rev-parse", "HEAD").strip(),
        git(root, "rev-parse", "--symbolic-full-name", "@{upstream}").strip(),
    )


def status(root: Path) -> bytes:
    """Return machine-readable working tree status."""
    return git(root, "status", "--porcelain=v1", "-z", "--untracked-files=all")


def snapshot(root: Path) -> tuple[bytes, bytes]:
    """Capture tracked corrections and reject unrelated file categories."""
    changes = status(root)
    for entry in changes.split(b"\0"):
        if entry and not entry.startswith(b" M "):
            raise ValueError(
                "Only unstaged modifications to tracked files may be published"
            )
    return changes, git(root, "diff", "--binary", "HEAD", "--")


def publish(
    root: Path, *, include_existing: bool = False, fail_fast: bool = False
) -> int:
    """Correct, validate and publish to the configured upstream."""
    try:
        original = identity(root)
        if include_existing:
            snapshot(root)
        elif status(root):
            raise ValueError("fix --push requires a clean working tree")
        if original[1] != git(root, "rev-parse", "@{upstream}").strip():
            raise ValueError("Local branch must match its upstream")
        branch = os.fsdecode(original[0]).removeprefix("refs/heads/")
        remote = os.fsdecode(
            git(root, "config", "--get", f"branch.{branch}.remote").strip()
        )
        target = os.fsdecode(
            git(root, "config", "--get", f"branch.{branch}.merge").strip()
        )
        if remote == "." or not target.startswith("refs/heads/"):
            raise ValueError("A remote branch upstream is required")
        base = [sys.executable, "-m", "forge_ci", "--repo", str(root)]
        if fail_fast:
            base.append("--fail-fast")
        for action in ("fix", "validate"):
            result = subprocess.run([*base, action], cwd=root, check=False)
            if result.returncode:
                return 1
            if identity(root) != original:
                raise ValueError("Branch or revision changed during correction")
            if action == "fix":
                corrected = snapshot(root)
            elif snapshot(root) != corrected:
                raise ValueError("Files changed during validation")
        if not corrected[0]:
            print("No corrections to publish.")
            return 0
        paths = [os.fsdecode(entry[3:]) for entry in corrected[0].split(b"\0") if entry]
        git(root, "--literal-pathspecs", "add", "--", *paths)
        if git(root, "diff", "--cached", "--binary", "HEAD", "--") != corrected[1]:
            raise ValueError("Staged corrections differ from validated changes")
        if git(root, "diff", "--binary", "--"):
            raise ValueError("Unstaged changes appeared before commit")
        message = (
            "chore: publish validated working tree changes"
            if include_existing
            else "style: apply deterministic quality corrections"
        )
        git(root, "commit", "-m", message)
        if status(root) or git(root, "rev-parse", "HEAD^").strip() != original[1]:
            raise ValueError("Unexpected changes after commit; refusing push")
        if git(root, "diff", "--binary", "HEAD^", "HEAD", "--") != corrected[1]:
            raise ValueError("Commit differs from validated corrections")
        subprocess.run(
            ["git", "push", "--", remote, f"HEAD:{target}"], cwd=root, check=True
        )
        return 0
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(
            f"Publication stopped: {exc}. Inspect git status before retrying.",
            file=sys.stderr,
        )
        return 1
