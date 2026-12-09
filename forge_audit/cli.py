"""Command-line interface for repository privacy audits."""

import argparse
import json
import os
import subprocess
from pathlib import Path

from forge_audit.policy import load_policy, safe_path
from forge_audit.scanner import scan_text


def main() -> int:
    """Scan tracked regular text files and report redacted candidates."""
    parser = argparse.ArgumentParser(prog="forge-audit")
    parser.add_argument("command", choices=["scan"])
    parser.add_argument("--full", action="store_true", required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--policy", type=Path)
    args = parser.parse_args()
    try:
        policy = load_policy(args.policy)
    except (OSError, ValueError):
        parser.error("Unable to load trusted audit policy")
    root = args.repo.resolve()
    identities = tuple(os.environ.get("FORGE_AUDIT_IDENTITIES", "").splitlines())
    paths = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    ).stdout.split(b"\0")
    count = 0
    skipped = 0
    failed = False
    for raw_path in sorted(set(paths)):
        if not raw_path:
            continue
        path = root / os.fsdecode(raw_path)
        if path.is_symlink() or not path.resolve().is_relative_to(root):
            skipped += 1
            continue
        try:
            if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
                skipped += 1
                continue
            content = path.read_bytes()
            if b"\0" in content:
                skipped += 1
                continue
            source = content.decode("utf-8")
        except (OSError, UnicodeError):
            skipped += 1
            continue
        for finding in scan_text(source, identities):
            if finding.detector in policy.disabled_detectors:
                continue
            failed = failed or policy.fails(finding.severity)
            count += 1
            print(json.dumps({
                "line": finding.line,
                "detector": finding.detector,
                "severity": finding.severity,
                "file": safe_path(os.fsdecode(raw_path), identities),
            }))
    print(json.dumps({"findings": count, "skipped": skipped}))
    return 2 if skipped else int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
