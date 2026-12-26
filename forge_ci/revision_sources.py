# SPDX-License-Identifier: MIT
"""Normalize dependency source URLs for provenance comparison."""

from __future__ import annotations

import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def git_source(url: str, *, declaration: bool = False) -> str:
    """Compare SSH and HTTPS Git transport without exposing user information."""
    if not declaration and (scp := re.fullmatch(r"(?:[^@/:]+@)?([A-Za-z0-9.-]+):([^/].*)", url)):
        url = f"ssh://{scp[1]}/{scp[2]}"
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"https", "ssh"}
        or not parsed.hostname
        or not parsed.path.strip("/")
        or (
            declaration
            and (
                parsed.password is not None
                or (
                    parsed.username is not None
                    and (parsed.scheme == "https" or parsed.username != "git")
                )
            )
        )
        or (declaration and (parsed.query or parsed.fragment))
    ):
        raise ValueError("Invalid Git repository URL")
    port = parsed.port
    default = 443 if parsed.scheme == "https" else 22
    host = parsed.hostname if port in {None, default} else f"{parsed.hostname}:{port}"
    return f"{host}{parsed.path.rstrip('/').removesuffix('.git')}"


def local_path(url: str) -> Path:
    """Resolve a local file URL without accepting a remote filesystem."""
    parsed = urlsplit(url)
    path = Path(unquote(parsed.path))
    if (
        parsed.scheme != "file"
        or parsed.netloc not in {"", "localhost"}
        or not path.is_absolute()
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Invalid local package URL")
    return path.resolve()
