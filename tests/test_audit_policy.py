"""Verify privacy policy and safe reporting contracts."""

from pathlib import Path

import pytest

from forge_audit.policy import Policy, load_policy, safe_path


def test_threshold() -> None:
    """Medium candidates do not fail the default policy."""
    assert not Policy().fails("medium")
    assert Policy().fails("high")
    assert Policy().fails("critical")


def test_invalid_threshold() -> None:
    """Invalid severity thresholds are rejected."""
    with pytest.raises(ValueError):
        Policy("unknown")


def test_policy_file(tmp_path: Path) -> None:
    """Explicit configuration controls the failure threshold."""
    path = tmp_path / "policy.toml"
    path.write_text('[privacy]\nfail_on = "medium"\n', encoding="utf-8")
    assert load_policy(path).fails("medium")


def test_sensitive_path() -> None:
    """Known private identities are not printed in paths."""
    assert safe_path("docs/SyntheticOwner.txt", ("syntheticowner",)) == "[redacted]"
    assert safe_path("docs/guide.md", ()) == "docs/guide.md"
