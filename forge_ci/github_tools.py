"""Shared developer-side GitHub operations."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path


def capture(root: Path, *args: str) -> str:
    """Run a command and return its standard output."""
    return subprocess.check_output(args, cwd=root, text=True).strip()


def repository(root: Path) -> str:
    """Resolve the GitHub repository from origin, not gh's implicit selection."""
    origin = capture(root, "git", "remote", "get-url", "origin")
    match = re.fullmatch(
        r"(?:https://github\.com/|git@github\.com:|ssh://git@github\.com/)"
        r"([\w.-]+/[\w.-]+?)(?:\.git)?/?",
        origin,
    )
    if not match:
        raise ValueError("origin must identify a GitHub repository")
    return match[1]


def clipboard(text: str) -> None:
    """Copy diagnostics or URLs without blocking indefinitely."""
    command = shutil.which("termux-clipboard-set")
    if command:
        try:
            subprocess.run([command], input=text, text=True, timeout=10, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            print(f"Clipboard warning: {exc}", file=sys.stderr)


def open_pr(root: Path, args: argparse.Namespace) -> int:
    """Find or create a PR without implicitly pushing a branch."""
    repo = repository(root)
    branch = capture(root, "git", "symbolic-ref", "--quiet", "--short", "HEAD")
    base = args.base or capture(
        root,
        "gh",
        "repo",
        "view",
        repo,
        "--json",
        "defaultBranchRef",
        "--jq",
        ".defaultBranchRef.name",
    )
    if not base or branch == base:
        raise ValueError("Source and target branches must differ")
    owner = repo.split("/")[0]
    url = capture(
        root,
        "gh",
        "pr",
        "list",
        "-R",
        repo,
        "--head",
        branch,
        "--base",
        base,
        "--state",
        "open",
        "--json",
        "url,headRepositoryOwner,isCrossRepository",
        "--jq",
        "[.[] | select(.isCrossRepository == false and "
        f'.headRepositoryOwner.login == "{owner}")] | .[0].url // empty',
    )
    if not url:
        remote = capture(
            root, "git", "ls-remote", "--exit-code", "origin", f"refs/heads/{branch}"
        )
        if remote.split()[0] != capture(root, "git", "rev-parse", "HEAD"):
            raise ValueError("Push the current branch to origin before creating a PR")
        command = [
            "gh",
            "pr",
            "create",
            "-R",
            repo,
            "--base",
            base,
            "--head",
            branch,
            "--fill",
        ]
        if args.title:
            command.extend(["--title", args.title])
        if args.body:
            command.extend(["--body", args.body])
        if args.draft:
            command.append("--draft")
        url = capture(root, *command)
    print(url)
    clipboard(url)
    if not args.no_browser:
        opener = shutil.which("termux-open-url") or shutil.which("xdg-open")
        if opener:
            try:
                subprocess.run([opener, url], timeout=10, check=True)
            except (OSError, subprocess.SubprocessError) as exc:
                print(f"Browser warning: {exc}", file=sys.stderr)
    return 0


def main(arguments: list[str] | None = None) -> int:
    """Dispatch developer commands without requiring quality configuration."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    commands = parser.add_subparsers(dest="action", required=True)
    pr = commands.add_parser("open-pr")
    pr.add_argument("--base")
    pr.add_argument("--title")
    pr.add_argument("--body")
    pr.add_argument("--draft", action="store_true")
    pr.add_argument("--no-browser", action="store_true")
    for name in ("watch-ci", "ci-logs"):
        command = commands.add_parser(name)
        command.add_argument("run_id", type=int)
        command.add_argument("--target-repo")
    args = parser.parse_args(arguments)
    root = args.repo.resolve()
    try:
        if args.action == "open-pr":
            return open_pr(root, args)
        repo = args.target_repo or repository(root)
        if args.action == "watch-ci":
            return subprocess.call(
                ["gh", "run", "watch", str(args.run_id), "-R", repo, "--exit-status"],
                cwd=root,
            )
        result = subprocess.run(
            ["gh", "run", "view", str(args.run_id), "-R", repo, "--log-failed"],
            cwd=root,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            check=False,
        )
        print(result.stdout, end="")
        clipboard(result.stdout)
        return result.returncode
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
