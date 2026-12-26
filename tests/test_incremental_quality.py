"""Regression coverage for incremental quality validation."""

import subprocess
import sys
from pathlib import Path

from quality_helpers import qualified_command


def test_multiple_roots_and_exceptions(tmp_path: Path) -> None:
    (tmp_path / "pyproject.toml").write_text("", encoding="utf-8")
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "python"\n'
        '[quality]\nmodule_roots = ["a", "b"]\nmax_module_lines = 1\n'
        'module_exceptions = "exceptions.toml"\n',
        encoding="utf-8",
    )
    for name in ("a", "b"):
        source = tmp_path / name
        source.mkdir()
        (source / "example.py").write_text("x = 1\ny = 2\n", encoding="utf-8")
    exceptions = tmp_path / "exceptions.toml"
    exceptions.write_text(
        '["a/example.py"]\nmax_lines = 2\nreason = "Legacy"\n',
        encoding="utf-8",
    )
    command = qualified_command(tmp_path, "size")
    result = subprocess.run(command, check=False, capture_output=True)
    assert result.returncode == 1
    assert b"b/example.py" in result.stdout
    assert b"a/example.py" not in result.stdout
    (tmp_path / "b/example.py").write_text("x = 1\n", encoding="utf-8")
    assert subprocess.run(command, check=False).returncode == 0
    exceptions.write_text(
        '["missing.py"]\nmax_lines = 2\nreason = "Legacy"\n',
        encoding="utf-8",
    )
    assert subprocess.run(command, check=False).returncode != 0


def test_typing_report_deduplicates_targets(tmp_path: Path) -> None:
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "python"\n', encoding="utf-8"
    )
    (tmp_path / "pyproject.toml").write_text(
        '[tool.mypy]\nfiles = ["src", "src/example.py"]\n', encoding="utf-8"
    )
    source = tmp_path / "src"
    source.mkdir()
    (source / "example.py").write_text("x = 1\n", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-I", "-m", "forge_ci.typing_report", "--root", str(tmp_path)],
        check=False,
        capture_output=True,
    )
    assert result.returncode == 0
    assert b"src: 1" in result.stdout
    assert b"Total: 1" in result.stdout
    assert b"not verified strict coverage" in result.stdout
