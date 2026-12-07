"""Execute installed and hosted validators against identical source fixtures."""

import subprocess
from pathlib import Path

import pytest

from forge_ci.hosted_static import plan
from forge_ci.static_commands import markdown, mermaid, validator

ENGINE = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("lines,exception", [(500, False), (501, False), (501, True)])
def test_static_execution(tmp_path: Path, lines: int, exception: bool) -> None:
    """Preserve source-relative exception paths and the exact size boundary."""
    root = tmp_path / "consumer"
    source = root / "src" / "example"
    source.mkdir(parents=True)
    (source / "large.py").write_text("# fixture\n" * lines, encoding="utf-8")
    (root / "README.md").write_text(
        "# Example\n\n```mermaid\ngraph TD\n A --> B\n```\n",
        encoding="utf-8",
    )
    registry = tmp_path / "repositories.toml"
    registry.write_text(
        "schema_version = 1\n[repositories.example.static]\n"
        'root = "src/example"\ndocs = "none"\n'
        f"size_exceptions = {str(exception).lower()}\n",
        encoding="utf-8",
    )
    size = validator("forge_ci.module_size", "--max-lines", "500", "--root", str(source))
    if exception:
        exceptions = root / "forge-ci-exceptions.toml"
        exceptions.write_text(
            '["large.py"]\nmax_lines = 501\nreason = "Fixture"\n',
            encoding="utf-8",
        )
        size.extend(["--exceptions", str(exceptions)])
    local = [markdown(root), mermaid(root, "forge-diagram-legend"), size]
    hosted = plan(ENGINE, registry, "example", root)
    for commands in (local, hosted):
        results = [
            subprocess.run(command, cwd=root, check=False, capture_output=True)
            for command in commands
        ]
        assert [result.returncode for result in results] == [
            0,
            1,
            int(lines > 500 and not exception),
        ]
    (root / "README.md").write_text(
        '<div class="forge-diagram-legend">Legend</div>\n'
        "[Missing](missing.md)\n",
        encoding="utf-8",
    )
    for commands in (local, hosted):
        assert subprocess.run(commands[0], cwd=root, check=False).returncode == 1
        assert subprocess.run(commands[1], cwd=root, check=False).returncode == 0
