"""Test safe synchronization without contacting a remote."""

from unittest.mock import Mock

import pytest

from forge_ci import synchronize


def test_clean_branch_synchronizes(monkeypatch, tmp_path):
    """Require the fetched revision before validation."""
    git = Mock(side_effect=["feature/test", "", "", "abc", "", "", "abc", ""])
    monkeypatch.setattr(synchronize, "git", git)
    assert synchronize.synchronize(tmp_path) == "abc"
    assert git.call_args_list[2].args == (tmp_path, "fetch", "origin")
    assert git.call_args_list[5].args == (
        tmp_path,
        "pull",
        "--ff-only",
        "origin",
        "feature/test",
    )


def test_dirty_branch_is_not_modified(monkeypatch, tmp_path):
    """Preserve tracked and untracked changes."""
    git = Mock(side_effect=["feature/test", " M local.py"])
    monkeypatch.setattr(synchronize, "git", git)
    with pytest.raises(ValueError, match="dirty"):
        synchronize.synchronize(tmp_path)
    assert git.call_count == 2


def test_revision_mismatch_stops_validation(monkeypatch, tmp_path):
    """Never validate an unintended revision."""
    git = Mock(side_effect=["feature/test", "", "", "abc", "", "", "def"])
    monkeypatch.setattr(synchronize, "git", git)
    with pytest.raises(ValueError, match="HEAD differs"):
        synchronize.synchronize(tmp_path)
