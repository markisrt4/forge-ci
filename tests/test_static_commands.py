"""Regression tests for shared static command construction."""

import sys
from pathlib import Path

from forge_ci.hosted_static import plan
from forge_ci.static_commands import markdown, mermaid, validator


def test_installed_validator() -> None:
    """Use isolated module execution for installed validators."""
    assert validator("forge_ci.module_size", "--root", "src") == [
        sys.executable,
        "-I",
        "-m",
        "forge_ci.module_size",
        "--root",
        "src",
    ]


def test_hosted_plan(tmp_path: Path) -> None:
    """Hosted checks reuse the same validator builders without importing target code."""
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        "schema_version = 1\n[repositories.example.static]\n"
        'root = "src"\ndocs = "interfaces"\nsize_exceptions = true\n',
        encoding="utf-8",
    )
    engine = tmp_path / "engine"
    root = tmp_path / "source"
    (root / "src").mkdir(parents=True)
    (root / "forge-ci-exceptions.toml").touch()
    commands = plan(engine, registry, "example", root)
    assert commands[1] == markdown(root, engine=engine)
    assert commands[2] == mermaid(root, "forge-diagram-legend", engine=engine)
    assert commands[3][-2:] == ["--exceptions", str(root / "forge-ci-exceptions.toml")]
    assert commands[0] == validator("forge_ci.interface_docs", "--root", str(root), engine=engine)


def test_policy_drift(tmp_path: Path) -> None:
    """Reject a consumer that disables a trusted documentation check."""
    import pytest

    from forge_ci.static_policy import verify_static_policy

    config = tmp_path / "forge-ci.toml"
    valid = (
        '[quality]\nmodule_root = "src"\nstages = ["docs", "size"]\n'
        "[documentation]\ninterface_contracts = true\nmarkdown_links = true\n"
        'mermaid_legends = true\nmermaid_legend_class = "forge-diagram-legend"\n'
    )
    config.write_text(valid, encoding="utf-8")
    verify_static_policy(tmp_path, "src", "interfaces", "false")
    config.write_text(
        valid.replace("interface_contracts = true", "interface_contracts = false"),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="interface_contracts"):
        verify_static_policy(tmp_path, "src", "interfaces", "false")
