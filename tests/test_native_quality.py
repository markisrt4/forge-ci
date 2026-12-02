"""Exercise native analysis and CTest stages."""

import json
import shutil
import subprocess
from pathlib import Path
from unittest.mock import patch

import pytest

from forge_ci.native_build import build
from forge_ci.native_quality import analyze
from forge_ci.native_quality import test_native as run_native_tests


def test_analysis_selection(tmp_path: Path) -> None:
    target = tmp_path / "build/forge-ci"
    target.mkdir(parents=True)
    source = tmp_path / "main.cpp"
    (target / "compile_commands.json").write_text(
        json.dumps([{"directory": str(tmp_path), "file": "main.cpp"}])
    )
    with (
        patch(
            "forge_ci.native_quality.sources",
            return_value=[source, tmp_path / "unused.cpp"],
        ),
        patch("forge_ci.native_quality.platform_tool", return_value="/bin/clang-tidy"),
        patch("forge_ci.native_quality.subprocess.run") as run,
    ):
        run.return_value.returncode = 0
        assert analyze(tmp_path, ["src"], {}) == 0
        assert run.call_count == 1
        assert run.call_args.args[0][-1] == str(source)


def test_missing_database(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="compile_commands"):
        analyze(tmp_path, ["src"], {})


def test_missing_ctest_configuration(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="CTest"):
        run_native_tests(tmp_path, {})


@pytest.mark.parametrize("exit_code", [0, 1])
def test_real_ctest(tmp_path: Path, exit_code: int) -> None:
    if not all(shutil.which(tool) for tool in ("cmake", "ctest", "make", "cc")):
        pytest.skip("Native build tools unavailable")
    (tmp_path / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.24)\n"
        "project(example LANGUAGES C)\n"
        "enable_testing()\n"
        "add_executable(example main.c)\n"
        "add_test(NAME example COMMAND example)\n"
    )
    (tmp_path / "main.c").write_text(f"int main(void) {{ return {exit_code}; }}\n")
    assert build(tmp_path, {}) == 0
    assert (run_native_tests(tmp_path, {}) == 0) is (exit_code == 0)
    assert (tmp_path / "build/forge-ci/forge-ci-tests.xml").is_file()


def test_real_analysis(tmp_path: Path) -> None:
    if not all(shutil.which(tool) for tool in ("cmake", "clang-tidy", "make", "cc")):
        pytest.skip("Native analysis tools unavailable")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "src").mkdir()
    (tmp_path / "src/main.c").write_text("int main(void) { return 0; }\n")
    (tmp_path / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.24)\n"
        "project(example LANGUAGES C)\n"
        "add_executable(example src/main.c)\n"
    )
    subprocess.run(["git", "add", "src/main.c"], cwd=tmp_path, check=True)
    assert build(tmp_path, {}) == 0
    assert analyze(tmp_path, ["src"], {}) == 0
