"""Exercise Python matrix selection without contacting hosted runners."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "development/python_matrix.py"


@pytest.mark.parametrize(
    ("repository", "requirement", "expected"),
    [
        ("library", ">=3.11", ["3.11", "3.12", "3.13"]),
        ("libNavigationForge", ">=3.12", ["3.12", "3.13"]),
        ("library", ">=3.11,<3.13", ["3.11", "3.12"]),
        ("OpenRoadCode", ">=3.11", ["3.12"]),
        ("library", ">=3.14", []),
        ("OpenRoadCode", ">=3.13", []),
    ],
)
def test_python_matrix(
    tmp_path: Path, repository: str, requirement: str, expected: list[str]
) -> None:
    """Select compatible hosted versions or reject an empty matrix."""
    manifest = tmp_path / "pyproject.toml"
    manifest.write_text(f'[project]\nrequires-python = "{requirement}"\n')
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), str(manifest), repository],
        capture_output=True,
        text=True,
        check=False,
    )
    if expected:
        assert result.returncode == 0, result.stderr
        assert json.loads(result.stdout) == expected
    else:
        assert result.returncode != 0
        assert "No hosted Python versions" in result.stderr
