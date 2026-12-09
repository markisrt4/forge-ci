"""Exercise runit source validation without installing any services."""

import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "development/validate_openroadcode_runit.sh"
REQUIRED = (
    "openroadcode-service-manager",
    "openroadcode-message-broker",
    "openroadcode-valhalla",
    "openroadcode-navigation",
    "openroadcode-automotive",
    "openroadcode-sdrforge",
    "log",
)


@pytest.mark.parametrize(
    ("scenario", "error"),
    [
        ("active", ""),
        ("missing", "Missing regular runit definition"),
        ("empty", "No runit definitions"),
        ("invalid", "syntax error"),
        ("supervise", "Unexpected runit supervise state"),
    ],
)
def test_runit_sources(tmp_path: Path, scenario: str, error: str) -> None:
    """Validate required sources and optional current definitions without ADS-B."""
    if scenario != "empty":
        for service in (*REQUIRED, "optional-service"):
            if scenario == "missing" and service == "openroadcode-sdrforge":
                continue
            definition = tmp_path / service / "run"
            definition.parent.mkdir()
            invalid = scenario == "invalid" and service == "optional-service"
            body = "if" if invalid else ":"
            definition.write_text(f"#!/bin/bash\n{body}\n")
    if scenario == "supervise":
        (tmp_path / "openroadcode-navigation" / "supervise").mkdir()

    result = subprocess.run(
        ["bash", str(SCRIPT), str(tmp_path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert (result.returncode == 0) == (not error)
    assert error in result.stderr
