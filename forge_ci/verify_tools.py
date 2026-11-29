"""Verify the installed Python quality toolchain."""

import subprocess
import sys

from forge_ci.policy import TOOL_VERSIONS


def main() -> int:
    """Reject missing or mismatched quality tools."""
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
    return status


if __name__ == "__main__":
    raise SystemExit(main())
