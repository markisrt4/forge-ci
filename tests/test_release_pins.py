"""Regression tests for the release pin editor."""

import subprocess
import sys
from pathlib import Path

import pytest

EDITOR = (
    (Path(__file__).resolve().parents[1] / "development/sync_release_pins.sh")
    .read_text()
    .split("<<'PY'\n", 1)[1]
    .split("\nPY\n", 1)[0]
)


@pytest.mark.parametrize(
    ("source", "version", "success"),
    [
        ("version=0.8.1\n", "0.8.2", True),
        ("version=0.8.2\n", "0.8.2", True),
        ("version=0.9.0\n", "0.8.2", False),
        ("version=0.8.1\nversion=0.8.1\n", "0.8.2", False),
        ("missing pin\n", "0.8.2", False),
    ],
)
def test_release_pin_editor(tmp_path, source, version, success):
    path = tmp_path / "scripts/install_forge_ci.sh"
    path.parent.mkdir()
    path.write_text(source)
    result = subprocess.run(
        [sys.executable, "-I", "-", "libSDRForge", version],
        input=EDITOR,
        text=True,
        cwd=tmp_path,
        capture_output=True,
        check=False,
    )
    assert (result.returncode == 0) is success
    assert path.read_text() == (f"version={version}\n" if success else source)
