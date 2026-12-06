"""Test trusted OCI policy and isolated execution arguments."""

from pathlib import Path

import pytest

from forge_ci.native_container import (
    application_setup,
    container_command,
    execution_policy,
)


def test_host_default(tmp_path: Path) -> None:
    registry = tmp_path / "repositories.toml"
    registry.write_text("schema_version = 1\n[repositories.example]\n")
    assert execution_policy(registry, "example") == ("host", "")


@pytest.mark.parametrize("runtime", ["docker", "podman"])
def test_digest_policy(tmp_path: Path, runtime: str) -> None:
    registry = tmp_path / "repositories.toml"
    image = "ghcr.io/example/native@sha256:" + "a" * 64
    registry.write_text(
        "schema_version = 1\n[repositories.example.native_execution]\n"
        f'runtime = "{runtime}"\nimage = "{image}"\n'
    )
    assert execution_policy(registry, "example") == (runtime, image)


def test_reject_mutable_image(tmp_path: Path) -> None:
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        "schema_version = 1\n[repositories.example.native_execution]\n"
        'runtime = "docker"\nimage = "ghcr.io/example/native:latest"\n'
    )
    with pytest.raises(ValueError):
        execution_policy(registry, "example")


@pytest.mark.parametrize("runtime", ["docker", "podman"])
def test_container_isolation(tmp_path: Path, runtime: str) -> None:
    root = tmp_path / "source"
    image = "ghcr.io/example/native@sha256:" + "a" * 64
    command = container_command(
        runtime,
        image,
        root,
        tmp_path / "engine",
        tmp_path / "output",
        root / "build/forge-ci",
        "forge-test",
    )
    assert command[0] == runtime
    assert "--network=none" in command
    assert "--read-only" in command
    assert "--cap-drop=ALL" in command
    assert "--privileged" not in command
    assert f"type=bind,src={root},dst=/workspace,readonly" in command
    assert image in command


def test_application_setup(tmp_path: Path) -> None:
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        'schema_version = 1\n[repositories.example]\npython_setup = "ci/setup.sh"\n'
    )
    root = tmp_path / "source"
    script = root / "ci/setup.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/sh\n")
    assert application_setup(registry, "example", root) == script
    script.unlink()
    script.symlink_to(registry)
    with pytest.raises(ValueError):
        application_setup(registry, "example", root)
