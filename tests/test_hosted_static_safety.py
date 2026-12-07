"""Guard the isolated hosted static validation boundary."""

from pathlib import Path

import pytest

from forge_ci.hosted_static import plan
from forge_ci.static_policy import verify_static_policy


def test_symlinked_config(tmp_path: Path) -> None:
    """Reject redirected consumer configuration."""
    (tmp_path / "forge-ci.toml").symlink_to(tmp_path / "outside.toml")
    with pytest.raises(ValueError, match="Unsafe"):
        verify_static_policy(tmp_path, "src", "interfaces", "false")


def test_symlinked_module_root(tmp_path: Path) -> None:
    """Reject source roots redirected outside the checkout."""
    root = tmp_path / "source"
    root.mkdir()
    (root / "src").symlink_to(tmp_path, target_is_directory=True)
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        'schema_version = 1\n[repositories.example]\n'
        'static = { root = "src", docs = "interfaces", size_exceptions = false }\n',
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Unsafe hosted module root"):
        plan(tmp_path, registry, "example", root)
