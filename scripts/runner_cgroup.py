"""! @brief Inspect dedicated cgroup v2 workload boundaries."""

from pathlib import Path


def workload_empty(group: Path) -> bool:
    """! @brief Confirm an existing cgroup has no processes in its subtree."""
    try:
        if not group.is_dir() or group.is_symlink():
            return False
        events = group / "cgroup.events"
        if events.is_symlink():
            return False
        values = [
            line.split()[1:]
            for line in events.read_text().splitlines()
            if line.split()[:1] == ["populated"]
        ]
        return values == [["0"]]
    except OSError:
        return False
