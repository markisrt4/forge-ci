"""Verify structured audit reports retain only sanitized records."""

import json

from forge_audit.report import Record, render_report


def test_json_report() -> None:
    """JSON consumers receive findings and summary."""
    record = Record(3, "private_identity", "high", "[redacted]")
    report = json.loads(render_report([record], 0, None, "json"))
    assert report["summary"]["findings"] == 1
    assert report["results"][0]["file"] == "[redacted]"


def test_sarif_report() -> None:
    """SARIF results include severity and sanitized locations."""
    record = Record(3, "private_identity", "high", "[redacted]")
    report = json.loads(render_report([record], 0, None, "sarif"))
    assert report["version"] == "2.1.0"
    result = report["runs"][0]["results"][0]
    assert result["level"] == "error"
    assert result["locations"][0]["physicalLocation"]["artifactLocation"]["uri"] == (
        "[redacted]"
    )


def test_jsonl_summary() -> None:
    """An empty scan still emits its summary."""
    assert json.loads(render_report([], 2, None, "jsonl"))["skipped"] == 2
