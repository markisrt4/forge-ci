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


@pytest.mark.parametrize("language", ["c", "cpp", "mixed"])
def test_native_templates(language: str) -> None:
    """Generate explicit native settings and hosted tool provisioning."""
    files = consumer_files(
        "src/example",
        "interfaces",
        "example/dist",
        "0.10.2",
        language=language,
        native_root="native/src",
        cmake_directory="native",
    )
    config = tomllib.loads(files["forge-ci.toml"])
    assert config["language"] == language
    assert config["native"]["source_roots"] == ["native/src"]
    assert config["native"]["build"]["source_directory"] == "native"
    assert "clang-format-18" in files[".github/workflows/forge-quality.yml"]


@pytest.mark.parametrize("extras", [[], ["dev"], ["quality"], ["dev", "quality"]])
def test_discovered_extras(extras: list[str]) -> None:
    """Request only declared extras during provisioning."""
    files = consumer_files(
        "library", "docstrings", "example/dist", "0.10.2", quality_extras=extras
    )
    workflow = files[".github/workflows/forge-quality.yml"]
    expected = "forge-ci setup" + "".join(f" --extra {name}" for name in extras)
    assert f"          {expected}\n" in workflow


def test_generated_workflow_validates_first_pull_request() -> None:
    """First PR must validate without waiting for registry enrollment."""
    from forge_ci.onboarding_templates import consumer_files

    files = consumer_files(
        "package", "docstrings", "example/forge-ci", "0.10.3",
        quality_extras=[],
    )
    workflow = files[".github/workflows/forge-quality.yml"]
    assert "  pull_request:" in workflow
    assert "forge-ci setup\\n" in workflow
    assert "forge-ci setup --extra" not in workflow
