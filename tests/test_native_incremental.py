"""Regression tests for native incremental validation policy."""

import pytest

from forge_ci.native_incremental import requires_full_gate


@pytest.mark.parametrize(
    "paths",
    [
        [],
        ["src/main.c"],
        ["include/api.hpp"],
        ["CMakeLists.txt"],
        ["cmake/toolchain.cmake"],
        ["forge-ci.toml"],
        [".clang-format"],
        ["Doxyfile"],
        ["src/module.py"],
        ["README.md", "src/main.cpp"],
        ["docs/example.cpp"],
        ["docs/../README.md"],
        ["/docs/readme.md"],
        ["unknown.md"],
        ["docs/config.json"],
        [""],
    ],
)
def test_full_gate_required(paths: list[str]) -> None:
    assert requires_full_gate(paths)


@pytest.mark.parametrize(
    "paths",
    [
        ["README.md"],
        ["CHANGELOG.md"],
        ["docs/guide.md", "docs/reference.rst"],
    ],
)
def test_documentation_candidates(paths: list[str]) -> None:
    assert not requires_full_gate(paths)
