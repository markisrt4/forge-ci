"""Test centralized dispatch without contacting GitHub."""

import json
from unittest.mock import Mock

from forge_ci import run_report


def test_dispatch_watches_exact_run(monkeypatch, tmp_path):
    """Watch the returned run rather than selecting the latest workflow."""
    calls = []

    def gh(*args):
        calls.append(args)
        if args[:3] == ("api", "--method", "POST"):
            return json.dumps({"workflow_run_id": 123})
        if args[0] == "api":
            return "a" * 40
        if args[1] == "download":
            raise OSError("No artifact")
        return json.dumps(
            {
                "status": "completed",
                "conclusion": "success",
                "displayTitle": "Validation",
                "url": "https://github.com/markisrt4/forge-ci/actions/runs/123",
                "jobs": [],
            }
        )

    watch = Mock()
    monkeypatch.setattr(run_report, "gh", gh)
    monkeypatch.setattr(run_report.subprocess, "run", watch)
    monkeypatch.setattr(run_report, "copy", Mock(return_value=True))
    assert (
        run_report.main(
            [
                "--dispatch",
                "OpenRoadCode",
                "--branch",
                "feature/native-adsb-map",
                "--output",
                str(tmp_path),
            ]
        )
        == 0
    )
    assert "inputs[expected_sha]=" + "a" * 40 in calls[1]
    assert "return_run_details=true" in calls[1]
    assert "inputs[apply]=false" in calls[1]
    command = watch.call_args.args[0]
    assert command[:4] == ["gh", "run", "watch", "123"]
    assert "--compact" in command
    assert "--exit-status" in command
    assert (tmp_path / "summary.txt").is_file()


def test_missing_dispatch_id_does_not_watch(monkeypatch):
    """Never guess a run ID after an ambiguous dispatch."""
    gh = Mock(side_effect=["a" * 40, ""])
    watch = Mock()
    monkeypatch.setattr(run_report, "gh", gh)
    monkeypatch.setattr(run_report.subprocess, "run", watch)
    assert (
        run_report.main(
            ["--dispatch", "OpenRoadCode", "--branch", "feature/native-adsb-map"]
        )
        == 1
    )
    watch.assert_not_called()
