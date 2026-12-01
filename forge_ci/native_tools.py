"""Report native tool availability without modifying the host environment."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass


@dataclass(frozen=True)
class Tool:
    """A discovered native executable and its reported version."""

    name: str
    path: str | None
    version: str | None


def probe(name: str) -> Tool:
    """Resolve a tool and query its version with a bounded timeout."""
    path = shutil.which(name)
    if path is None:
        return Tool(name, None, None)
    try:
        result = subprocess.run(
            [path, "--version"],
            capture_output=True,
            text=True,
            errors="replace",
            timeout=10,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return Tool(name, path, None)
    lines = (result.stdout or result.stderr).strip().splitlines()
    return Tool(name, path, lines[0] if result.returncode == 0 and lines else None)


def doctor(language: str) -> int:
    """Report required formatting and prospective build dependencies."""
    if language not in {"c", "cpp"}:
        raise ValueError("Unsupported native language")
    compiler_names = ("gcc", "clang") if language == "c" else ("g++", "clang++")
    names = ("clang-format", "clang-tidy", "cmake", "ctest", *compiler_names)
    tools = {name: probe(name) for name in names}
    for name, tool in tools.items():
        requirement = "required" if name == "clang-format" else "optional"
        detail = tool.version or ("version unavailable" if tool.path else "not found")
        print(f"{name} ({requirement}): {detail}")
    return int(tools["clang-format"].version is None)
