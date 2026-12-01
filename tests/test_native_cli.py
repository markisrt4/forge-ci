"""Exercise mixed-language quality dispatch through the public CLI."""

import sys
from pathlib import Path
from unittest.mock import patch

import pytest

from forge_ci.cli import main


@pytest.mark.parametrize("python_status,native_status", [(0, 0), (1, 0), (0, 1)])
def test_mixed_check(tmp_path: Path, python_status: int, native_status: int) -> None:
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "mixed"\n[native]\nsource_roots = ["src"]\n'
    )
    with (
        patch.object(sys, "argv", ["forge-ci", "--repo", str(tmp_path), "check"]),
        patch(
            "forge_ci.cli.main", side_effect=[python_status, native_status]
        ) as dispatch,
    ):
        assert main() == int(bool(python_status or native_status))
        assert dispatch.call_count == 2
        python_config = dispatch.call_args_list[0].kwargs["_config"]
        native_config = dispatch.call_args_list[1].kwargs["_config"]
        assert python_config["language"] == "python"
        assert "native" not in python_config
        assert native_config["language"] == "cpp"
        assert native_config["native"]["source_roots"] == ["src"]


def test_mixed_fail_fast(tmp_path: Path) -> None:
    (tmp_path / "forge-ci.toml").write_text(
        'schema_version = 1\nlanguage = "mixed"\n[native]\nsource_roots = ["src"]\n'
    )
    with (
        patch.object(
            sys, "argv", ["forge-ci", "--repo", str(tmp_path), "--fail-fast", "check"]
        ),
        patch("forge_ci.cli.main", return_value=1) as dispatch,
    ):
        assert main() == 1
        assert dispatch.call_count == 1
