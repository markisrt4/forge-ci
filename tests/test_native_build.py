"""Test native build configuration and real compilation when tools exist."""

import shutil
import json
from pathlib import Path
from unittest.mock import patch

import pytest

from forge_ci.native_build import build


@pytest.mark.parametrize(
    "settings",
    [
        {"directory": "../outside"},
        {"directory": "."},
        {"jobs": 0},
        {"jobs": True},
        {"compiler": "unknown"},
        {"configuration": "unknown"},
        {"warnings_as_errors": "yes"},
        {"unknown": True},
    ],
)
def test_invalid_settings(tmp_path: Path, settings: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        build(tmp_path, settings)


def test_configure_failure(tmp_path: Path) -> None:
    (tmp_path / "CMakeLists.txt").touch()
    with (
        patch("forge_ci.native_build.shutil.which", return_value="/usr/bin/cmake"),
        patch("forge_ci.native_build.subprocess.run") as run,
    ):
        run.return_value.returncode = 2
        assert build(tmp_path, {}) == 2
        assert run.call_count == 1


@pytest.mark.parametrize("language,extension", [("C", "c"), ("CXX", "cpp")])
def test_real_build(tmp_path: Path, language: str, extension: str) -> None:
    if not shutil.which("cmake") or not shutil.which("make"):
        pytest.skip("CMake and Make are required")
    if not shutil.which("cc" if language == "C" else "c++"):
        pytest.skip("Native compiler unavailable")
    (tmp_path / "CMakeLists.txt").write_text(
        f"cmake_minimum_required(VERSION 3.24)\n"
        f"project(example LANGUAGES {language})\n"
        f"add_executable(example main.{extension})\n"
    )
    (tmp_path / f"main.{extension}").write_text("int main(void) { return 0; }\n")
    assert build(tmp_path, {}) == 0
    assert (tmp_path / "build/forge-ci/compile_commands.json").is_file()


def test_sanitizer_cache_isolation(tmp_path: Path) -> None:
    if not all(shutil.which(tool) for tool in ("cmake", "make", "gcc", "g++")):
        pytest.skip("Native toolchain unavailable")
    (tmp_path / "CMakeLists.txt").write_text(
        "cmake_minimum_required(VERSION 3.24)\n"
        "project(example LANGUAGES C)\n"
        "add_executable(example main.c)\n"
    )
    (tmp_path / "main.c").write_text("int main(void) { return 0; }\n")
    database = tmp_path / "build/forge-ci/compile_commands.json"
    assert build(tmp_path, {"compiler": "gcc", "sanitizer": "undefined"}) == 0
    assert "-fsanitize=undefined" in json.loads(database.read_text())[0]["command"]
    assert build(tmp_path, {"compiler": "gcc", "sanitizer": "none"}) == 0
    assert "-fsanitize=" not in json.loads(database.read_text())[0]["command"]
