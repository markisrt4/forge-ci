"""Recognize image metadata containers without decoding image pixels."""

from forge_audit.scanner import Finding


def inspect_binary(content: bytes) -> list[Finding] | None:
    """Flag metadata-bearing images; return None for unsupported binaries."""
    if content.startswith(b"\xff\xd8"):
        findings = []
        offset = 2
        while offset + 4 <= len(content):
            if content[offset] != 255:
                break
            marker = content[offset + 1]
            if marker in (0xDA, 0xD9):
                break
            length = int.from_bytes(content[offset + 2:offset + 4], "big")
            if length < 2 or offset + 2 + length > len(content):
                return None
            if marker == 0xE1:
                findings.append(Finding(1, "image_metadata_candidate", "medium"))
            offset += 2 + length
        return findings
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        offset = 8
        findings = []
        while offset + 12 <= len(content):
            length = int.from_bytes(content[offset:offset + 4], "big")
            kind = content[offset + 4:offset + 8]
            if offset + 12 + length > len(content):
                return None
            if kind in (b"eXIf", b"tEXt", b"iTXt", b"zTXt"):
                findings.append(Finding(1, "image_metadata_candidate", "medium"))
            if kind == b"IEND":
                return findings
            offset += 12 + length
        return None
    return None
