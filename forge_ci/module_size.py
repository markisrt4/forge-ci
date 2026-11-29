"""Validate Python module size without modifying source files."""

import argparse
from pathlib import Path


def main() -> int:
    """Report modules exceeding the configured physical line limit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--max-lines", type=int, default=500)
    args = parser.parse_args()
    if not args.root.is_dir() or args.max_lines < 1:
        parser.error("Require an existing source directory and positive line limit")
    failed = False
    for path in sorted(args.root.rglob("*.py")):
        if {"__pycache__", "unit_test"}.intersection(path.relative_to(args.root).parts):
            continue
        if path.is_symlink():
            continue
        with path.open(encoding="utf-8") as source:
            count = sum(1 for _ in source)
        if count > args.max_lines:
            print(f"{path}: {count} lines (limit {args.max_lines})")
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
