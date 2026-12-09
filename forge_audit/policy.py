"""Trusted audit policy and redaction helpers."""

import tomllib
from dataclasses import dataclass
from pathlib import Path

from forge_audit.scanner import scan_text

SEVERITIES = ("low", "medium", "high", "critical")


@dataclass(frozen=True)
class Policy:
    """Audit reporting and failure threshold."""

    fail_on: str = "high"
    disabled_detectors: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        """Reject invalid severity thresholds."""
        if self.fail_on not in SEVERITIES:
            raise ValueError("Invalid audit severity threshold")

    def fails(self, severity: str) -> bool:
        """Return whether a finding reaches the failure threshold."""
        return SEVERITIES.index(severity) >= SEVERITIES.index(self.fail_on)


def load_policy(path: Path | None) -> Policy:
    """Load an explicitly selected trusted policy file."""
    if path is None:
        return Policy()
    with path.open("rb") as stream:
        data = tomllib.load(stream)
    section = data.get("privacy", {})
    if not isinstance(section, dict):
        raise ValueError("Invalid privacy policy")
    threshold = section.get("fail_on", "high")
    disabled = section.get("disabled_detectors", [])
    if not isinstance(threshold, str) or not isinstance(disabled, list):
        raise ValueError("Invalid privacy policy")
    if not all(isinstance(item, str) for item in disabled):
        raise ValueError("Invalid detector list")
    return Policy(threshold, tuple(disabled))


def safe_path(path: str, identities: tuple[str, ...]) -> str:
    """Hide candidate identifiers in relative file paths."""
    if scan_text(path, identities) or any(ord(char) < 32 for char in path):
        return "[redacted]"
    return path
