"""Exercise release certification without remote actions."""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    ("scenario", "dispatch", "status"),
    [
        ("success", False, 0),
        ("active", False, 0),
        ("failed", True, 0),
        ("immediate_failure", True, 1),
        ("new", True, 0),
        ("resume", False, 0),
        ("transient", True, 0),
    ],
)
def test_release_dispatch(tmp_path, scenario, dispatch, status):
    """Reuse eligible runs and observe newly dispatched failures."""
    registry = tmp_path / "registry.toml"
    registry.write_text(
        "schema_version = 1\n[repositories.example.release]\n"
        'branch = "main"\npins = "installer"\n'
    )
    gh = tmp_path / "gh"
    gh.write_text(
        """#!/usr/bin/env python3
import os
import sys
from pathlib import Path

args = sys.argv[1:]
scenario = os.environ["SCENARIO"]
marker = Path(os.environ["DISPATCH_MARKER"])
if args[0] == "api":
    print("a" * 40)
elif args[:2] == ["workflow", "run"]:
    assert "expected_sha=" + "a" * 40 in args
    assert "request_id=release-123-example-" + "a" * 40 in args
    assert not marker.exists()
    marker.touch()
elif args[:2] == ["run", "list"]:
    query = args[args.index("--jq") + 1]
    assert "release-123-example-" + "a" * 40 in query
    if "max // 0" in query:
        print(10 if scenario in ("failed", "immediate_failure") else 0)
    elif ".databaseId >" in query:
        assert marker.exists()
        print(11)
    elif scenario in ("success", "active", "resume"):
        print(10)
elif args[:2] == ["run", "view"]:
    assert args[2] == ("11" if marker.exists() else "10")
    retry = marker.with_suffix(".retry")
    if scenario == "transient" and not retry.exists():
        retry.touch()
        sys.exit(1)
    print("completed:failure" if scenario == "immediate_failure" else "completed:success")
else:
    sys.exit(2)
"""
    )
    gh.chmod(0o700)
    jq = tmp_path / "jq"
    jq.write_text("#!/bin/sh\nprintf 'main\\n'\n")
    jq.chmod(0o700)
    marker = tmp_path / "dispatched"
    summary = tmp_path / "summary"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}:{os.environ['PATH']}",
        "FORGE_CI_OWNER": "example-org",
        "FORGE_CI_REGISTRY": str(registry),
        "GITHUB_RUN_ID": "456" if scenario == "resume" else "123",
        "FORGE_CI_CERTIFICATION_RUN_ID": "123",
        "GITHUB_STEP_SUMMARY": str(summary),
        "SCENARIO": scenario,
        "DISPATCH_MARKER": str(marker),
    }
    result = subprocess.run(
        ["bash", str(ROOT / "development/validate_release_consumers.sh")],
        env=env,
        cwd=tmp_path,
        check=False,
        timeout=10,
    )
    assert result.returncode == status
    assert marker.exists() is dispatch
    assert ("passed" in summary.read_text()) is (status == 0)
