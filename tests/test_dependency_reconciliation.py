"""Regression coverage for coordinated dependency reconciliation."""

from types import SimpleNamespace
from unittest.mock import patch

from forge_ci import revisions


def test_matching_revision_still_resolves_transitive_dependencies() -> None:
    """A matching Git revision must not bypass dependency resolution."""
    target = "libmusicforge @ git+https://github.com/example/music.git@" + "a" * 40
    dep = revisions.Dependency("libmusicforge", target)
    status = revisions.Status(dep.name, "installed", result="matching")
    with (
        patch.object(revisions.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run,
        patch.object(revisions, "inspect", return_value=status),
    ):
        assert revisions.reconcile_requirements([(dep, status)], dry_run=False)
    command = run.call_args.args[0]
    assert target in command
    assert "--no-deps" not in command


def test_dry_run_resolves_missing_revision_without_installing() -> None:
    """Preview the full resolver request even when a root is missing."""
    dep = revisions.Dependency("example", "example>=1")
    status = revisions.Status(dep.name, ">=1")
    with (
        patch.object(revisions.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run,
        patch.object(revisions, "inspect") as inspect,
    ):
        assert revisions.reconcile_requirements([(dep, status)], dry_run=True)
    assert "--dry-run" in run.call_args.args[0]
    inspect.assert_not_called()


def test_resolver_failure_stops_verification() -> None:
    """Do not report successful reconciliation after resolver failure."""
    dep = revisions.Dependency("example", "example>=1")
    status = revisions.Status(dep.name, ">=1")
    with (
        patch.object(revisions.subprocess, "run", return_value=SimpleNamespace(returncode=1)),
        patch.object(revisions, "inspect") as inspect,
    ):
        assert not revisions.reconcile_requirements([(dep, status)], dry_run=False)
    inspect.assert_not_called()


def test_post_install_revision_mismatch_fails() -> None:
    """A successful pip exit is insufficient without provenance verification."""
    dep = revisions.Dependency("example", "example")
    status = revisions.Status(dep.name, "installed", result="revision-mismatch")
    with (
        patch.object(revisions.subprocess, "run", return_value=SimpleNamespace(returncode=0)),
        patch.object(revisions, "inspect", return_value=status),
    ):
        assert not revisions.reconcile_requirements([(dep, status)], dry_run=False)
