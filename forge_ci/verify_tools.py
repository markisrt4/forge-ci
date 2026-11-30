"""Verify the installed Python quality toolchain."""

import argparse
import subprocess
import sys

from forge_ci.policy import TOOL_VERSIONS


def main() -> int:
    """Reject missing or mismatched quality tools."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-build", action="store_true")
    args = parser.parse_args()
    status = 0
    for tool in ("ruff", "mypy", "pytest"):
        command = (
            ["ruff", "--version"]
            if tool == "ruff"
            else [sys.executable, "-m", tool, "--version"]
        )
        expected = TOOL_VERSIONS[tool]
        try:
            output = subprocess.check_output(command, text=True).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"{tool}: {exc}", file=sys.stderr)
            status = 1
            continue
        if output.split()[:2] != [tool, expected]:
            print(f"{tool}: expected {expected}, got {output}", file=sys.stderr)
            status = 1
    if args.require_build:
        try:
            subprocess.check_output(
                [sys.executable, "-m", "build", "--version"], text=True
            )
        except (OSError, subprocess.CalledProcessError):
            print(
                "build: required for library packaging; run forge-ci setup-tools",
                file=sys.stderr,
            )
            status = 1
    return status


if __name__ == "__main__":
    raise SystemExit(main())
