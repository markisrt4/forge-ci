"""Regression coverage for independent documentation enforcement."""

import tomllib
from pathlib import Path

import pytest

from forge_ci.hosted_static import plan
from forge_ci.onboarding_assessment import assess
from forge_ci.onboarding_templates import consumer_files
from forge_ci.registry import documentation_profile
from forge_ci.static_policy import verify_static_policy


def _registry(tmp_path: Path, *, combined: bool) -> Path:
    registry = tmp_path / "repositories.toml"
    policy = (
        "documentation = { doxygen_docstrings = true, interface_contracts = true, "
        "markdown_links = true, mermaid_legends = true, "
        'mermaid_legend_class = "forge-diagram-legend" }\n'
        if combined
        else ""
    )
    registry.write_text(
        "schema_version = 1\n[repositories.example]\n"
        'static = { root = "src", docs = "interfaces", '
        "size_exceptions = false }\n" + policy,
        encoding="utf-8",
    )
    return registry


def test_legacy_registry_mode_remains_compatible(tmp_path: Path) -> None:
    """Legacy interface-only policies still resolve correctly."""
    registry = _registry(tmp_path, combined=False)
    assert documentation_profile(registry, "example") == (
        False,
        True,
        True,
        True,
        "forge-diagram-legend",
    )


def test_combined_hosted_plan(tmp_path: Path) -> None:
    """Both documentation validators are scheduled before link and size checks."""
    registry = _registry(tmp_path, combined=True)
    root = tmp_path / "consumer"
    (root / "src").mkdir(parents=True)
    commands = plan(tmp_path, registry, "example", root)
    assert all(command[1:4] == ["-I", "-B", "-c"] for command in commands)
    assert all(command[5] == str(tmp_path) for command in commands)
    assert [command[6] for command in commands] == [
        "forge_ci_engine.check_docstrings",
        "forge_ci.interface_docs",
        "forge_ci_engine.check_markdown_links",
        "forge_ci_engine.check_mermaid_legends",
        "forge_ci.module_size",
    ]


def test_combined_policy_rejects_drift(tmp_path: Path) -> None:
    """No consumer can quietly turn off Doxygen while keeping interfaces."""
    config = tmp_path / "forge-ci.toml"
    valid = (
        '[quality]\nmodule_root = "src"\nstages = ["docs", "size"]\n'
        "[documentation]\ndoxygen_docstrings = true\n"
        "interface_contracts = true\nmarkdown_links = true\n"
        'mermaid_legends = true\nmermaid_legend_class = "forge-diagram-legend"\n'
    )
    config.write_text(valid, encoding="utf-8")
    verify_static_policy(
        tmp_path,
        "src",
        "interfaces",
        "false",
        doxygen=True,
        interfaces=True,
    )
    config.write_text(
        valid.replace("doxygen_docstrings = true", "doxygen_docstrings = false"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="doxygen_docstrings"):
        verify_static_policy(
            tmp_path,
            "src",
            "interfaces",
            "false",
            doxygen=True,
            interfaces=True,
        )


def test_assessment_reports_both_documentation_gates(tmp_path: Path) -> None:
    """Both violations remain visible and require semantic corrections."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "example_if.py").write_text(
        '"""! @brief Example interfaces."""\n'
        "class Example:\n"
        '    """! @brief Example interface."""\n'
        "    def convert(self, value: int) -> int:\n"
        '        """! @brief Return a value."""\n'
        "        return value\n",
        encoding="utf-8",
    )
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "python"\n'
        '[quality]\nmodule_root = "src"\n'
        "[documentation]\ndoxygen_docstrings = true\n"
        "interface_contracts = true\n",
        encoding="utf-8",
    )
    report = assess(tmp_path)
    assert report["documentation"] == "both"
    assert {"doxygen_docstrings", "interface_contracts"} <= set(report["requirements"])
    rules = {item["rule"] for item in report["findings"]}
    assert {"doxygen_docstrings", "interface_contracts"} <= rules


@pytest.mark.parametrize("docs", ["docstrings", "interfaces"])
def test_onboarding_templates_enforce_both(docs: str) -> None:
    """Legacy CLI choices now emit a single standardized policy."""
    files = consumer_files("src/example", docs, "example/dist", "0.10.3")
    config = tomllib.loads(files["forge-ci.toml"])
    assert config["documentation"]["doxygen_docstrings"] is True
    assert config["documentation"]["interface_contracts"] is True


def test_legacy_override_does_not_hide_explicit_interface_gate(
    tmp_path: Path,
) -> None:
    """Selecting a legacy Doxygen override cannot disable declared contracts."""
    source = tmp_path / "src"
    source.mkdir()
    (source / "__init__.py").write_text('"""! @brief Example."""\n', encoding="utf-8")
    (tmp_path / "forge-ci.toml").write_text(
        'language = "python"\n'
        "[quality]\nmodule_root = 'src'\n"
        "[documentation]\ndoxygen_docstrings = true\n"
        "interface_contracts = true\n",
        encoding="utf-8",
    )
    report = assess(tmp_path, docs="docstrings")
    assert report["documentation"] == "both"


def test_registry_rejects_malformed_documentation_requirement(tmp_path: Path) -> None:
    """Reject truthy strings instead of silently disabling a required gate."""
    registry = _registry(tmp_path, combined=True)
    registry.write_text(
        registry.read_text(encoding="utf-8").replace(
            "doxygen_docstrings = true", 'doxygen_docstrings = "true"'
        ),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="doxygen_docstrings"):
        documentation_profile(registry, "example")
