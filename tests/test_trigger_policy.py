"""Verify automatic validation is opt-in for feature branches."""

from forge_ci.trigger_policy import permits_push


def test_push_policy(tmp_path):
    """Default branches run read-only validation; feature pushes do not."""
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        'schema_version = 1\n[repositories.example]\nenabled = true\n'
    )
    assert permits_push(registry, "example", "main", "main")
    assert not permits_push(registry, "example", "feature/test", "main")
    assert not permits_push(registry, "unknown", "main", "main")
    registry.write_text(
        'schema_version = 1\n[repositories.example]\nenabled = true\n'
        'feature_push = true\ndefault_branch_push = false\n'
    )
    assert permits_push(registry, "example", "feature/test", "main")
    assert not permits_push(registry, "example", "main", "main")
