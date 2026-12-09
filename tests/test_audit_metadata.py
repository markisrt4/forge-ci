"""Test commit metadata auditing without real personal information."""

from pathlib import Path

import pytest

from forge_audit.metadata import commit_records


def test_metadata_redaction(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Commit metadata findings do not retain original identities."""
    oid = "a" * 40

    def fake_git(root: Path, *args: str) -> bytes:
        if args[0] == "rev-list":
            return oid.encode("ascii") + b"\n"
        return (
            b"author SyntheticOwner <owner@example.org> 0 +0000\n"
            b"committer SyntheticOwner <owner@example.org> 0 +0000\n"
            b"\nSyntheticOwner test message\n"
        )

    monkeypatch.setattr("forge_audit.metadata.git_bytes", fake_git)
    records = list(commit_records(tmp_path, ("SyntheticOwner",)))
    assert sum(record.detector == "private_identity" for record in records) == 3
    assert "SyntheticOwner" not in repr(records)
    assert "owner@example.org" not in repr(records)
