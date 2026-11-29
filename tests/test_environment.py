"""Regression tests for quality environment provisioning."""

from pathlib import Path
from unittest.mock import patch

import pytest

from forge_ci.environment import provision, quality_python


def test_create_environment(tmp_path: Path) -> None:
    with patch("forge_ci.environment.subprocess.run") as run:
        assert provision(tmp_path) == quality_python(tmp_path)
        assert run.call_count == 1
        assert run.call_args.kwargs["check"] is True


def test_reuse_environment(tmp_path: Path) -> None:
    interpreter = quality_python(tmp_path)
    interpreter.parent.mkdir(parents=True)
    interpreter.touch()
    (tmp_path / ".venv-quality" / "pyvenv.cfg").touch()
    with patch("forge_ci.environment.subprocess.run") as run:
        assert provision(tmp_path) == interpreter
        run.assert_not_called()


def test_reject_incomplete_environment(tmp_path: Path) -> None:
    (tmp_path / ".venv-quality").mkdir()
    with pytest.raises(ValueError, match="incomplete"):
        provision(tmp_path)


def test_reject_symlink_environment(tmp_path: Path) -> None:
    target = tmp_path / "other"
    target.mkdir()
    (tmp_path / ".venv-quality").symlink_to(target, target_is_directory=True)
    with pytest.raises(ValueError, match="symlink"):
        provision(tmp_path)
