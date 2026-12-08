"""Regression tests for read-only standards assessment and safe migration."""

from pathlib import Path

import pytest

from forge_ci.onboarding_assessment import assess
from forge_ci_engine.check_docstrings import documentation_fixes


@pytest.mark.parametrize(
    ("language", "native"),
    [("python", False), ("c", True), ("cpp", True), ("mixed", True)],
)
def test_languages_report_applicable_requirements(
    tmp_path: Path, language: str, native: bool
) -> None:
    """Only native profiles require native quality gates."""
    (tmp_path / "forge-ci.toml").write_text(
        f'schema_version = 1\nlanguage = "{language}"\n'
    )
    report = assess(tmp_path)
    assert ("native_build" in report["requirements"]) is native
    assert ("ruff_check" in report["requirements"]) is (language in {"python", "mixed"})
    assert report["certified"] is False


def test_doxygen_migration_is_classified_by_actual_recheck(tmp_path: Path) -> None:
    """Missing semantic parameter descriptions are never marked safe."""
    source = tmp_path / "source"
    source.mkdir()
    module = source / "api.py"
    module.write_text(
        '"""Example public API."""\n'
        'def convert(value: float) -> float:\n'
        '    """Return the converted measurement."""\n'
        '    return value\n'
    )
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "python"\n'
        'doxygen_root = "source"\n'
        '[quality]\nmodule_root = "source"\n'
    )
    before = module.read_bytes()
    report = assess(tmp_path)
    assert before == module.read_bytes()
    docs = [item for item in report["findings"] if item["rule"] == "doxygen_docstrings"]
    assert any(item["automatic"] for item in docs)
    assert any(not item["automatic"] for item in docs)
    corrected = documentation_fixes(module, root=source)
    assert '"""! @brief' in corrected
    assert "return value" in corrected


def test_mermaid_legend_and_broken_links(tmp_path: Path) -> None:
    """Keep content violations reviewable rather than inserting filler."""
    (tmp_path / "docs.md").write_text(
        "# Architecture\n\n```mermaid\nflowchart LR\nA --> B\n```\n\n"
        "[Bad link](missing.md)\n"
    )
    report = assess(tmp_path)
    rules = {item["rule"] for item in report["findings"]}
    assert {"markdown_links", "mermaid_legends"} <= rules
    assert all(
        not item["automatic"]
        for item in report["findings"]
        if item["rule"] in {"markdown_links", "mermaid_legends"}
    )


def test_reject_checkout_that_does_not_exist(tmp_path: Path) -> None:
    """A missing directory is not a successful empty assessment."""
    with pytest.raises(ValueError, match="Checkout does not exist"):
        assess(tmp_path / "missing")


def test_missing_source_root_is_reported(tmp_path: Path) -> None:
    """An incomplete Doxygen profile cannot pass by skipping all files."""
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "python"\n'
        'doxygen_root = "missing"\n'
    )
    report = assess(tmp_path)
    assert any(item["rule"] == "module_root" for item in report["findings"])
