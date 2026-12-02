"""Exercise native Doxygen validation."""

import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from forge_ci.native_docs import documentation


def test_missing_config(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="repository-local"):
        documentation(tmp_path, ["src"], "missing")


def test_strict_settings(tmp_path: Path) -> None:
    (tmp_path / "Doxyfile").write_text("WARNINGS = NO\n")
    with (
        patch("forge_ci.native_docs.sources", return_value=[tmp_path / "main.h"]),
        patch("forge_ci.native_docs.platform_tool", return_value="/usr/bin/doxygen"),
        patch("forge_ci.native_docs.subprocess.run") as run,
    ):
        run.return_value.returncode = 1
        assert documentation(tmp_path, ["src"], "Doxyfile") == 1
        settings = run.call_args.kwargs["input"]
        assert "WARN_AS_ERROR = YES" in settings
        assert "WARN_IF_UNDOCUMENTED = YES" in settings


@pytest.mark.parametrize("documented", [True, False])
def test_real_doxygen(tmp_path: Path, documented: bool) -> None:
    if not shutil.which("doxygen"):
        pytest.skip("Doxygen unavailable")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "src").mkdir()
    comment = "/** A documented class. */\n" if documented else ""
    (tmp_path / "src/example.hpp").write_text(comment + "class Example {};\n")
    subprocess.run(["git", "add", "src/example.hpp"], cwd=tmp_path, check=True)
    (tmp_path / "Doxyfile").write_text(
        "PROJECT_NAME = Example\nOUTPUT_DIRECTORY = docs\n"
        "GENERATE_HTML = YES\nGENERATE_LATEX = NO\nQUIET = YES\n"
    )
    assert (documentation(tmp_path, ["src"], "Doxyfile") == 0) is documented
