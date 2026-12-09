"""Detect candidate privacy exposures without retaining matched values."""

import ipaddress
import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Finding:
    """A redacted candidate exposure."""

    line: int
    detector: str
    severity: str


_PATTERNS = (
    ("email", r"\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b"),
    ("mac", r"\b(?:[0-9a-fA-F]{2}:){5}[0-9a-fA-F]{2}\b"),
    ("personal_path", r"(?:/home/|/Users/|[A-Za-z]:\\Users\\)[^\s/\\]+"),
    ("private_key", r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----"),
)
_IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
_EXAMPLE_NETWORKS = tuple(
    ipaddress.ip_network(value)
    for value in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")
)


def scan_text(text: str, identities: tuple[str, ...] = ()) -> list[Finding]:
    """Return redacted, line-level findings for text."""
    findings: list[Finding] = []
    for number, line in enumerate(text.splitlines(), 1):
        for detector, pattern in _PATTERNS:
            if re.search(pattern, line):
                severity = "critical" if detector == "private_key" else "medium"
                findings.append(Finding(number, detector, severity))
        if any(value and value.casefold() in line.casefold() for value in identities):
            findings.append(Finding(number, "private_identity", "high"))
        for match in _IPV4.finditer(line):
            try:
                address = ipaddress.IPv4Address(match.group())
            except ValueError:
                continue
            if address.is_loopback or address.is_unspecified:
                continue
            if any(address in network for network in _EXAMPLE_NETWORKS):
                continue
            findings.append(Finding(number, "ipv4", "medium"))
            break
    return findings
