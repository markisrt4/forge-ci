"""Execute trusted registry static checks inside the isolated hosted runner."""

import os
import subprocess
import sys
from pathlib import Path

from forge_ci.registry import static_profile
from forge_ci.static_commands import markdown, mermaid, validator


def plan(engine: Path, registry: Path, repository: str, root: Path) -> list[list[str]]:
    """Resolve the trusted hosted documentation and size policy."""
    module_root, docs, exceptions = static_profile(registry, repository)
    source = root / module_root
    commands = []
    if docs == "docstrings":
        commands.append(
            validator(
                "forge_ci_engine.check_docstrings", "--root", str(source), engine=engine
            )
        )
    elif docs == "interfaces":
        commands.append(
            validator("forge_ci.interface_docs", "--root", str(root), engine=engine)
        )
    commands.extend(
        [
            markdown(root, engine=engine),
            mermaid(root, "forge-diagram-legend", engine=engine),
        ]
    )
    size = validator(
        "forge_ci.module_size",
        "--max-lines",
        "500",
        "--root",
        str(source),
        engine=engine,
    )
    if exceptions == "true":
        size.extend(["--exceptions", str(root / "forge-ci-exceptions.toml")])
    commands.append(size)
    return commands


def main() -> int:
    """Run all independent hosted static checks."""
    engine = Path(__file__).resolve().parents[1]
    registry = Path(
        os.environ.get("FORGE_CI_REGISTRY", str(engine / "repositories.toml"))
    )
    status = 0
    for command in plan(engine, registry, sys.argv[1], Path.cwd()):
        if subprocess.run(command, check=False).returncode:
            status = 1
    return status
