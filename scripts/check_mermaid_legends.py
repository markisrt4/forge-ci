#!/usr/bin/env python3
"""Require a configured diagram legend in Markdown documents that use Mermaid."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Iterator
from pathlib import Path

EXCLUDED_PARTS = {
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "build",
    "dist",
}

MERMAID_FENCE = "```mermaid"


def iter_markdown(root: Path) -> Iterator[Path]:
    for path in root.rglob("*.md"):
        if any(
            part in EXCLUDED_PARTS or part.startswith(".venv-")
            for part in path.relative_to(root).parts
        ):
            continue
        yield path


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--legend-class", required=True)
    args = parser.parse_args()
    root = args.root.resolve()
    marker = f'class="{args.legend_class}"'
    missing = []

    for path in iter_markdown(root):
        text = path.read_text(encoding="utf-8")
        if MERMAID_FENCE in text and marker not in text:
            missing.append(path.relative_to(root))

    if missing:
        print(
            "Mermaid documents missing the configured diagram legend:",
            file=sys.stderr,
        )
        for path in missing:
            print(f"  {path}", file=sys.stderr)
        return 1

    print("Mermaid legend check passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
