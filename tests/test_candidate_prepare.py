"""Exercise stable release candidate version selection."""

import pytest

from forge_release.candidate_prepare import select_version


@pytest.mark.parametrize(
    ("bump", "expected"),
    [("patch", "0.12.4"), ("minor", "0.13.0"), ("major", "1.0.0")],
)
def test_select_version(bump: str, expected: str) -> None:
    """Reset lower version components when incrementing."""
    assert select_version("0.12.3", bump, None) == expected


def test_custom_version() -> None:
    """Require a strictly increasing explicit version."""
    assert select_version("0.12.3", None, "0.14.1") == "0.14.1"
    with pytest.raises(ValueError):
        select_version("0.12.3", None, "0.12.3")
    with pytest.raises(ValueError):
        select_version("0.12.3", "patch", "0.14.1")
