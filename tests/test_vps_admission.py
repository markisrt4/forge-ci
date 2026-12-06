"""! @brief Exercise shell workload admission without touching host locks."""

import shutil
import subprocess
from pathlib import Path

import pytest


@pytest.mark.skipif(shutil.which("flock") is None, reason="flock required")
@pytest.mark.parametrize(
    ("state", "allowed"),
    [
        ("clean", True),
        ("missing", False),
        ("runner.pending", False),
        ("independent.pending", False),
        ("symlink", False),
        ("busy", False),
    ],
)
def test_shell_admission(tmp_path: Path, state: str, allowed: bool) -> None:
    """! @brief Reject missing state, stale markers and competing locks."""
    root = tmp_path / "locks"
    root.mkdir()
    (root / "workload.lock").touch()
    admission = root / "admission"
    if state != "missing":
        admission.mkdir()
    if state.endswith(".pending"):
        (admission / state).mkdir()
    if state == "symlink":
        (admission / "runner.pending").symlink_to(root / "absent")
    source = Path("infrastructure/vps_storage_lock.sh").read_text()
    helper = tmp_path / "helper.sh"
    helper.write_text(source.replace("/var/lib/forge-ci-locks", str(root)))
    command = 'source "$1"; forge_workload_lock try-exclusive'
    if state == "busy":
        command = 'exec 9<"$2"; flock -x 9; ' + command
    result = subprocess.run(
        ["bash", "-c", command, "bash", str(helper), str(root / "workload.lock")],
        check=False,
        timeout=5,
    )
    assert (result.returncode == 0) is allowed
