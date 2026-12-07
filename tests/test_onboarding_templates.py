"""Validate generated consumer provisioning templates."""

import tomllib

import pytest

from forge_ci.onboarding_templates import consumer_files


def test_consumer_files() -> None:
    """Generate matching static policy and a pinned checksum installer."""
    files = consumer_files("src/example", "interfaces", "example/dist", "0.10.2")
    config = tomllib.loads(files["forge-ci.toml"])
    assert config["quality"]["module_root"] == "src/example"
    assert config["documentation"]["interface_contracts"] is True
    installer = files["scripts/install_forge_ci.sh"]
    assert "version=0.10.2" in installer
    assert "sha256sum -c -" in installer
    assert "example/dist" in installer


def test_invalid_distribution() -> None:
    """Reject unsafe shell interpolation."""
    with pytest.raises(ValueError):
        consumer_files("src/example", "interfaces", "example/$(id)", "0.10.2")


def test_manual_workflow() -> None:
    """Generate manual read-only validation using the shared quality gate."""
    workflow = consumer_files("src/example", "interfaces", "example/dist", "0.10.2")[
        ".github/workflows/forge-quality.yml"
    ]
    assert "workflow_dispatch:" in workflow
    assert "push:" not in workflow
    assert "contents: read" in workflow
    assert "forge-ci quality" in workflow
    assert "bash scripts/install_forge_ci.sh" in workflow
