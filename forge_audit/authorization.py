"""Authorize audit requests independently of validation dispatch."""

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class AuditGrant:
    """Trusted installation and repository identity with permitted audit scopes."""

    installation_id: int
    repository_id: int
    scopes: frozenset[str]


@dataclass(frozen=True)
class AuditRequest:
    """Immutable revision and installation identity for an audit."""

    installation_id: int
    repository_id: int
    sha: str
    scope: str


def authorize(request: AuditRequest, grant: AuditGrant, profiles: Path) -> Path:
    """Resolve an authorized profile by immutable GitHub identifiers."""
    if (
        request.installation_id <= 0
        or request.repository_id <= 0
        or request.installation_id != grant.installation_id
        or request.repository_id != grant.repository_id
        or request.scope not in {"changed", "full", "history"}
        or request.scope not in grant.scopes
        or not re.fullmatch(r"[0-9a-f]{40}", request.sha)
        or request.sha == "0" * 40
    ):
        raise ValueError("Unauthorized audit request")
    root = profiles.resolve(strict=True)
    directory = root / str(request.installation_id)
    path = directory / f"{request.repository_id}.toml"
    if directory.is_symlink() or path.is_symlink() or not path.is_file():
        raise ValueError("Missing or unsafe installation profile")
    return path


def check_result(status: int) -> dict[str, str]:
    """Return fixed public check text without findings or private configuration."""
    if status == 0:
        return {"conclusion": "success", "summary": "Audit policy passed."}
    if status == 1:
        return {"conclusion": "failure", "summary": "Audit policy failed."}
    return {"conclusion": "failure", "summary": "Audit coverage incomplete."}
