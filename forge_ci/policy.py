"""Shared Python quality policy and tool version requirements."""

from typing import Final

POLICY_VERSION: Final = 1
TOOL_VERSIONS: Final = {
    "ruff": "0.17.6",
    "mypy": "2.4.1",
    "pytest": "9.2.0",
    "doxygen": "1.15.0",
}
MANDATORY_STAGES: Final = (
    "check",
    "types",
    "docs",
    "size",
    "test",
    "build",
)
DEFAULT_MODULE_LIMIT: Final = 500
DEFAULT_TEST_TIMEOUT: Final = 300
DEFAULT_FAULTHANDLER_TIMEOUT: Final = 30
DEFAULT_LOG_RETENTION: Final = 30


def missing_stages(stages: list[str], *, application: bool = False) -> tuple[str, ...]:
    """Return mandatory stages absent from a proposed validation plan."""
    return tuple(
        stage
        for stage in MANDATORY_STAGES
        if stage not in stages and not (application and stage == "build")
    )
