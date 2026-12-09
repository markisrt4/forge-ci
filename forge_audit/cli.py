"""Command-line interface for repository privacy audits."""

import argparse
import json
import os
import subprocess
from pathlib import Path

from forge_audit.scanner import scan_text


def main() -> int:
    """Scan tracked regular text files and report redacted candidates."""
    parser = argparse.ArgumentParser(prog="forge-audit")
    parser.add_argument("command", choices=["scan"])
    parser.add_argument("--full", action="store_true", required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    root = args.repo.resolve()
    identities = tuple(os.environ.get("FORGE_AUDIT_IDENTITIES", "").splitlines())
    paths = subprocess.run(
        ["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True
    ).stdout.split(b"\0")
    count = 0
    skipped = 0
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
            count += 1
            print(json.dumps({
                "line": finding.line,
                "detector": finding.detector,
                "severity": finding.severity,
                "file": "[redacted]",
            }))
    print(json.dumps({"findings": count, "skipped": skipped}))
    return 2 if skipped else int(count > 0)


if __name__ == "__main__":
    raise SystemExit(main())
