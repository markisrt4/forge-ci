"""! @brief Verify fail-closed cgroup population inspection."""

from pathlib import Path

import pytest

from infrastructure.runner_cgroup import workload_empty


@pytest.mark.parametrize(
    ("events", "expected"),
    [
        ("populated 0\nfrozen 0\n", True),
        ("populated 1\nfrozen 0\n", False),
        ("frozen 0\n", False),
        ("populated 0\npopulated 1\n", False),
        ("populated\n", False),
        ("populated 2\n", False),
        (None, False),
    ],
)
def test_workload_empty(tmp_path: Path, events: str | None, expected: bool) -> None:
    """! @brief Accept only explicit unambiguous empty population state."""
    if events is not None:
        (tmp_path / "cgroup.events").write_text(events)
    assert workload_empty(tmp_path) is expected


def test_missing_group(tmp_path: Path) -> None:
    """! @brief Missing workload boundaries cannot prove termination."""
    assert not workload_empty(tmp_path / "missing")
