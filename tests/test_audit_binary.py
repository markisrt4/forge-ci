"""Verify conservative binary metadata detection."""

from forge_audit.binary import inspect_binary
from forge_audit.scanner import Finding


def test_jpeg_metadata() -> None:
    """APP1 metadata is flagged without returning its contents."""
    data = b"\xff\xd8\xff\xe1\x00\x06Exif\xff\xd9"
    assert inspect_binary(data) == [Finding(1, "image_metadata_candidate", "medium")]


def test_unknown_binary() -> None:
    """Unsupported formats must not be treated as clean."""
    assert inspect_binary(b"\x00unknown") is None
