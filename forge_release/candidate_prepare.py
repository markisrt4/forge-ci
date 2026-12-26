"""Plan and approve local release candidate metadata changes."""

import argparse
import json
import re
import subprocess
import tomllib
from pathlib import Path

from forge_core.ecosystem import Record, profile
from forge_release.operations import approval


def select_version(current: str, bump: str | None, explicit: str | None) -> str:
    """Resolve a strictly increasing stable semantic version."""
    from forge_release.cli import version_tuple

    old = version_tuple(current)
    if bool(bump) == bool(explicit):
        raise ValueError("Select exactly one of --bump or --version")
    if explicit:
        if version_tuple(explicit) <= old:
            raise ValueError("Candidate version must exceed current metadata")
        return explicit
    parts = list(old)
    index = ("major", "minor", "patch").index(bump or "")
    parts[index] += 1
    parts[index + 1 :] = [0] * (2 - index)
    return ".".join(map(str, parts))


def git(root: Path, *args: str) -> str:
    """Read local Git state without invoking a remote operation."""
    try:
        return subprocess.check_output(["git", *args], cwd=root, text=True, timeout=30).strip()
    except subprocess.SubprocessError as exc:
        raise ValueError(f"Git candidate check failed: {args[0]}") from exc


def remote_candidate(root: Path, branch: str, version: str, revision: str) -> str:
    """Reject remote tags and divergent candidate branches without fetching objects."""
    if "origin" not in git(root, "remote").splitlines():
        return "local-only"
    refs = git(
        root,
        "ls-remote",
        "--refs",
        "origin",
        f"refs/heads/{branch}",
        f"refs/tags/v{version}",
        f"refs/tags/{version}",
    )
    for line in refs.splitlines():
        sha, ref = line.split()
        if ref.startswith("refs/tags/"):
            raise ValueError("Candidate tag already exists remotely")
        if sha != revision:
            raise ValueError("Remote candidate branch differs from source revision")
    return refs


def prepare_candidate(args: argparse.Namespace, root: Path) -> Record:
    """Approve local branch and metadata preparation without publishing."""
    if git(root, "status", "--porcelain"):
        raise ValueError("Candidate preparation requires a clean working tree")
    manifest = root / "pyproject.toml"
    original = manifest.read_text(encoding="utf-8")
    current = tomllib.loads(original)["project"]["version"]
    version = select_version(current, args.bump, args.version)
    branch = git(root, "branch", "--show-current")
    rules = profile(args.profile).get("policy", {})
    prefix = rules.get("release_branch_prefix", "release/")
    base = rules.get("branch", "main")
    if not isinstance(prefix, str) or not prefix or not prefix.endswith("/"):
        raise ValueError("Invalid release branch prefix")
    expected = f"{prefix}{version}"
    git(root, "check-ref-format", "--branch", expected)
    if branch not in {base, expected}:
        raise ValueError(f"Switch to {base} or {expected} before preparing")
    if branch != expected and git(root, "branch", "--list", expected):
        raise ValueError(f"Existing candidate branch {expected}; switch to it first")
    if git(root, "tag", "--list", f"v{version}", version):
        raise ValueError("Candidate tag already exists locally")
    revision = git(root, "rev-parse", "HEAD")
    if args.revision and args.revision != revision:
        raise ValueError("Candidate revision differs from checkout")
    if args.branch and args.branch != branch:
        raise ValueError("Candidate branch differs from checkout")
    remote = remote_candidate(root, expected, version, revision)
    updated, count = re.subn(
        rf'(?m)^version = "{re.escape(current)}"$',
        f'version = "{version}"',
        original,
    )
    if count != 1 or tomllib.loads(updated)["project"]["version"] != version:
        raise ValueError("Cannot uniquely update canonical project version")
    artifacts = {manifest: (original, updated)}
    shared = root / "forge_ci/consumer-manifest.json"
    if shared.exists():
        if shared.is_symlink():
            raise ValueError("Unsafe shared manifest")
        previous = shared.read_text(encoding="utf-8")
        data = json.loads(previous)
        if data.get("release") != current:
            raise ValueError("Shared manifest release differs from project metadata")
        data["release"] = version
        artifacts[shared] = (previous, json.dumps(data, indent=2, sort_keys=True) + "\n")
    plan: Record = {
        "branch": expected,
        "source_branch": branch,
        "remote": remote,
        "revision": revision,
        "current_version": current,
        "version": version,
        "metadata": [str(path.relative_to(root)) for path in artifacts],
    }
    approval(args, plan)
    if (
        git(root, "status", "--porcelain")
        or git(root, "rev-parse", "HEAD") != revision
        or git(root, "branch", "--show-current") != branch
    ):
        raise ValueError("Checkout changed during candidate preparation")
    if remote_candidate(root, expected, version, revision) != remote:
        raise ValueError("Remote candidate changed after approval")
    if branch != expected:
        git(root, "switch", "-c", expected)
    try:
        for path, (_, content) in artifacts.items():
            path.write_text(content, encoding="utf-8")
    except OSError:
        for path, (content, _) in artifacts.items():
            if path.read_text(encoding="utf-8") != content:
                path.write_text(content, encoding="utf-8")
        if branch != expected:
            git(root, "switch", branch)
            git(root, "branch", "-d", expected)
        raise
    return dict(plan, state="prepared")
