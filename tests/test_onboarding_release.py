"""Exercise release artifact verification without network access."""

import hashlib
from pathlib import Path

import pytest

from forge_ci.onboarding_release import verify_checksums


def test_release_checksums(tmp_path: Path) -> None:
    """Accept intact assets and reject corrupted assets."""
    names = ("bootstrap_quality.sh", "forge_ci-0.10.2-py3-none-any.whl")
    digest = hashlib.sha256(b"asset").hexdigest()
    for name in names:
        (tmp_path / name).write_bytes(b"asset")
    (tmp_path / "SHA256SUMS").write_text(
        "".join(f"{digest}  {name}\n" for name in names), encoding="utf-8"
    )
    verify_checksums(tmp_path, "0.10.2")
    (tmp_path / names[0]).write_bytes(b"corrupted")
    with pytest.raises(ValueError, match="checksum mismatch"):
        verify_checksums(tmp_path, "0.10.2")
