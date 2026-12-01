"""Regression coverage for guarded correction publication."""

import subprocess
from pathlib import Path

import pytest

from forge_ci.publish import Publication, git


@pytest.fixture
def checkout(tmp_path: Path) -> Path:
    """Create a tracked checkout with a local bare upstream."""
    remote = tmp_path / "remote.git"
    root = tmp_path / "checkout"
    subprocess.run(["git", "init", "--bare", str(remote)], check=True)
    root.mkdir()
    git(root, "init", "-b", "main")
    git(root, "config", "user.name", "Forge Test")
    git(root, "config", "user.email", "forge@example.invalid")
    (root / "source.py").write_text("value = 1\n")
    git(root, "add", "source.py")
    git(root, "commit", "-m", "initial")
    git(root, "remote", "add", "origin", str(remote))
    git(root, "push", "-u", "origin", "main")
    return root


def test_no_changes(checkout: Path) -> None:
    """A clean validation must not create a commit."""
    before = git(checkout, "rev-parse", "HEAD")
    publication = Publication(checkout)
    publication.capture()
    assert publication.finish() == 0
    assert git(checkout, "rev-parse", "HEAD") == before


def test_validated_changes(checkout: Path) -> None:
    """Only the captured corrections reach the upstream."""
    publication = Publication(checkout)
    (checkout / "source.py").write_text("value = 2\n")
    publication.capture()
    assert publication.finish() == 0
    assert git(checkout, "rev-parse", "HEAD") == git(
        checkout, "rev-parse", "@{upstream}"
    )
    assert git(checkout, "show", "HEAD:source.py") == b"value = 2\n"


def test_mutation_rejected(checkout: Path) -> None:
    """Changes after capture cannot be published."""
    before = git(checkout, "rev-parse", "HEAD")
    publication = Publication(checkout)
    (checkout / "source.py").write_text("value = 2\n")
    publication.capture()
    (checkout / "source.py").write_text("value = 3\n")
    with pytest.raises(ValueError, match="changed during validation"):
        publication.finish()
    assert git(checkout, "rev-parse", "HEAD") == before


def test_untracked_mutation_rejected(checkout: Path) -> None:
    """New untracked files invalidate publication."""
    publication = Publication(checkout)
    publication.capture()
    (checkout / "unexpected.py").write_text("value = 3\n")
    with pytest.raises(ValueError, match="Only unstaged modifications"):
        publication.finish()
