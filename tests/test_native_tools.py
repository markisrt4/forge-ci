"""Exercise native diagnostics without installed native tools."""

import subprocess
from unittest.mock import patch

import pytest

from forge_ci.native_tools import Tool, doctor, probe


def test_missing_tool() -> None:
    with patch("forge_ci.native_tools.platform_tool", return_value=None):
        assert probe("clang-format") == Tool("clang-format", None, None)


@pytest.mark.parametrize("status", [0, 1])
def test_version(status: int) -> None:
    result = subprocess.CompletedProcess(
        ["clang-format", "--version"], status, "clang-format version 19\n", ""
    )
    with (
        patch("forge_ci.native_tools.platform_tool", return_value="/bin/clang-format"),
        patch("forge_ci.native_tools.subprocess.run", return_value=result),
    ):
        tool = probe("clang-format")
    assert tool.version == ("clang-format version 19" if status == 0 else None)


def test_timeout() -> None:
    with (
        patch("forge_ci.native_tools.platform_tool", return_value="/bin/clang-format"),
        patch(
            "forge_ci.native_tools.subprocess.run",
            side_effect=subprocess.TimeoutExpired("clang-format", 10),
        ),
    ):
        assert probe("clang-format").version is None


@pytest.mark.parametrize("language,compiler", [("c", "gcc"), ("cpp", "g++")])
@pytest.mark.parametrize("available", [False, True])
def test_doctor(
    language: str, compiler: str, available: bool, capsys: pytest.CaptureFixture[str]
) -> None:
    def fake_probe(name: str) -> Tool:
        if name == "clang-format" and available:
            return Tool(name, "/bin/clang-format", "version 19")
        return Tool(name, None, None)

    with patch("forge_ci.native_tools.probe", side_effect=fake_probe):
        assert doctor(language) == int(not available)
    output = capsys.readouterr().out
    assert f"{compiler} (optional): not found" in output
    assert "clang-format (required):" in output
