"""Command-line interface for repository privacy audits."""

import argparse
import json
import os
import subprocess
from pathlib import Path

from forge_audit.git_scope import changed_paths, git_bytes, historical_blobs
from forge_audit.metadata import commit_records
from forge_audit.policy import load_policy, safe_path
from forge_audit.report import Record, render_report
from forge_audit.scanner import scan_text
from forge_audit.secrets import scan_secrets


def main() -> int:
    """Scan tracked regular text files and report redacted candidates."""
    parser = argparse.ArgumentParser(prog="forge-audit")
    parser.add_argument("command", choices=["scan"])
    scope = parser.add_mutually_exclusive_group(required=True)
    scope.add_argument("--full", action="store_true")
    scope.add_argument("--changed", action="store_true")
    scope.add_argument("--history", "--all-refs", action="store_true")
    parser.add_argument("--base", default="HEAD^")
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--commit-metadata", action="store_true")
    parser.add_argument("--format", choices=["jsonl", "json", "sarif"], default="jsonl")
    parser.add_argument("--gitleaks-config", type=Path)
    args = parser.parse_args()
    try:
        policy = load_policy(args.policy)
    except (OSError, ValueError):
        parser.error("Unable to load trusted audit policy")
    root = args.repo.resolve()
    identities = tuple(os.environ.get("FORGE_AUDIT_IDENTITIES", "").splitlines())
    entries: list[tuple[str | None, bytes]]
    try:
        if args.history:
            entries = [(oid, path) for oid, path in historical_blobs(root)]
        elif args.changed:
            entries = [(None, path) for path in changed_paths(root, args.base)]
        else:
            paths = git_bytes(root, "ls-files", "-z").split(b"\0")
            entries = [(None, path) for path in sorted(set(paths))]
    except (OSError, subprocess.CalledProcessError, ValueError):
        print(json.dumps({"error": "Unable to enumerate Git scope"}))
        return 2
    records: list[Record] = []
    skipped = 0
    failed = False
    for oid, raw_path in entries:
        if not raw_path:
            continue
        path = root / os.fsdecode(raw_path)
        try:
            if oid is not None:
                size = int(git_bytes(root, "cat-file", "-s", oid))
                if size > 8 * 1024 * 1024:
                    skipped += 1
                    continue
                content = git_bytes(root, "cat-file", "blob", oid)
            elif args.changed:
                spec = "HEAD:" + os.fsdecode(raw_path)
                size = int(git_bytes(root, "cat-file", "-s", spec))
                if size > 8 * 1024 * 1024:
                    skipped += 1
                    continue
                content = git_bytes(root, "cat-file", "blob", spec)
            else:
                if path.is_symlink() or not path.resolve().is_relative_to(root):
                    skipped += 1
                    continue
                if not path.is_file() or path.stat().st_size > 8 * 1024 * 1024:
                    skipped += 1
                    continue
                content = path.read_bytes()
            if b"\0" in content:
                skipped += 1
                continue
            source = content.decode("utf-8")
        except (OSError, UnicodeError, ValueError, subprocess.CalledProcessError):
            skipped += 1
            continue
        for finding in scan_text(source, identities):
            if finding.detector in policy.disabled_detectors:
                continue
            failed = failed or policy.fails(finding.severity)
            records.append(Record(
                finding.line, finding.detector, finding.severity,
                safe_path(os.fsdecode(raw_path), identities), oid,
            ))
    if args.commit_metadata:
        try:
            for record in commit_records(root, identities):
                if record.detector not in policy.disabled_detectors:
                    records.append(record)
                    failed = failed or policy.fails(record.severity)
        except (OSError, ValueError, subprocess.CalledProcessError):
            skipped += 1
    secret_status = None
    if args.gitleaks_config is not None:
        secret_status = scan_secrets(
            root, history=args.history, config=args.gitleaks_config
        )
        failed = failed or secret_status == 1
    print(render_report(records, skipped, secret_status, args.format))
    return 2 if skipped or secret_status == 2 else int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
