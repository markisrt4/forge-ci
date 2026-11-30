"""Compare mypy diagnostic multisets independently of source line shifts."""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

_ERROR = re.compile(r"^(.+?\.py):\d+(?::\d+)?: error: (.+)$")
_SUMMARY = re.compile(r"^Found (\d+) errors? in .*checked \d+ source files?\)$")
_SUCCESS = re.compile(r"^Success: no issues found in \d+ source files?$")


def diagnostics(source: str) -> Counter[tuple[str, str]]:
    """Reject incomplete logs rather than treating missing errors as success."""
    result: Counter[tuple[str, str]] = Counter()
    expected: int | None = None
    for line in source.splitlines():
        match = _ERROR.match(line)
        if match:
            result[(match[1], match[2])] += 1
        summary = _SUMMARY.match(line)
        if summary:
            expected = int(summary[1])
        elif _SUCCESS.match(line):
            expected = 0
    if expected is None or expected != sum(result.values()):
        raise ValueError("Incomplete or unsupported mypy diagnostic log")
    return result


def main() -> int:
    """Require fewer diagnostics and no newly introduced diagnostic signatures."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    args = parser.parse_args()
    before = diagnostics(args.before.read_text(encoding="utf-8"))
    after = diagnostics(args.after.read_text(encoding="utf-8"))
    introduced = after - before
    print(f"Before: {sum(before.values())}; after: {sum(after.values())}")
    for (path, message), count in sorted(introduced.items()):
        print(f"New diagnostic ({count}): {path}: {message}")
    return int(bool(introduced) or sum(after.values()) >= sum(before.values()))


if __name__ == "__main__":
    raise SystemExit(main())
