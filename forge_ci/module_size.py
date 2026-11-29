"""Validate Python module size without modifying source files."""

import argparse
import tomllib
from pathlib import Path


def main() -> int:
    """Report modules exceeding the configured physical line limit."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--max-lines", type=int, default=500)
    parser.add_argument("--exceptions", type=Path)
    args = parser.parse_args()
    if not args.root.is_dir() or args.max_lines < 1:
        parser.error("Require an existing source directory and positive line limit")
    exceptions: dict[str, int] = {}
    if args.exceptions is not None:
        try:
            with args.exceptions.open("rb") as stream:
                entries = tomllib.load(stream)
            for name, entry in entries.items():
                if (
                    not isinstance(entry, dict)
                    or set(entry) != {"max_lines", "reason"}
                    or type(entry["max_lines"]) is not int
                    or entry["max_lines"] <= args.max_lines
                    or not isinstance(entry["reason"], str)
                    or not entry["reason"].strip()
                    or Path(name).is_absolute()
                    or not (args.root / name).resolve().is_relative_to(
                        args.root.resolve()
                    )
                    or not (args.root / name).is_file()
                ):
                    parser.error(f"Invalid module exception: {name}")
                exceptions[name] = entry["max_lines"]
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
    failed = False
    for path in sorted(args.root.rglob("*.py")):
        if {"__pycache__", "unit_test"}.intersection(path.relative_to(args.root).parts):
            continue
        if path.is_symlink():
            continue
        with path.open(encoding="utf-8") as source:
            count = sum(1 for _ in source)
        limit = exceptions.get(path.relative_to(args.root).as_posix(), args.max_lines)
        if count > limit:
            print(f"{path}: {count} lines (limit {limit})")
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
