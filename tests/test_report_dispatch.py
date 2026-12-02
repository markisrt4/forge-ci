"""Test centralized dispatch without contacting GitHub."""

import json
from unittest.mock import Mock

from forge_ci import run_report


def test_dispatch_watches_exact_run(monkeypatch, tmp_path):
    """Watch the returned run rather than selecting the latest workflow."""
    calls = []
    statuses = iter(["queued", "queued", "in_progress", "completed"])

    def gh(*args):
        calls.append(args)
        if args[:3] == ("api", "--method", "POST"):
            return json.dumps({"workflow_run_id": 123})
        if args[0] == "api":
            return "a" * 40
        if args[1] == "view" and args[-1] == "status,conclusion":
            status = next(statuses, "completed")
            return json.dumps(
                {
                    "status": status,
                    "conclusion": "success" if status == "completed" else "",
                }
            )
        if args[1] == "download":
            raise OSError("No artifact")
        return json.dumps(
            {
                "status": "completed",
                "conclusion": "success",
                "displayTitle": "Validation",
                "url": "https://github.com/example-org/central-ci/actions/runs/123",
                "jobs": [],
            }
        )

    sleep = Mock()
    monkeypatch.setattr(run_report, "gh", gh)
    monkeypatch.setattr(run_report.time, "sleep", sleep)
    monkeypatch.setattr(run_report, "copy", Mock(return_value=True))
    assert (
        run_report.main(
            [
                "--dispatch",
                "OpenRoadCode",
                "--target-repo",
                "example-org/central-ci",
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
    assert sleep.call_count == 3
    assert all(call[2] == "123" for call in calls if call[:2] == ("run", "view"))
    assert calls[6][:2] == ("run", "view")
    assert (tmp_path / "summary.txt").is_file()


def test_missing_dispatch_id_does_not_watch(monkeypatch):
    """Never guess a run ID after an ambiguous dispatch."""
    gh = Mock(side_effect=["a" * 40, ""])
    sleep = Mock()
    monkeypatch.setattr(run_report, "gh", gh)
    monkeypatch.setattr(run_report.time, "sleep", sleep)
    assert (
        run_report.main(
            [
                "--dispatch",
                "consumer",
                "--branch",
                "feature/change",
                "--target-repo",
                "example-org/central-ci",
            ]
        )
        == 1
    )
    sleep.assert_not_called()
    assert gh.call_count == 2
