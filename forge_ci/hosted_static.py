"""Execute trusted registry static checks inside the isolated hosted runner."""

import os
import subprocess
import sys
from pathlib import Path

from forge_ci.registry import static_profile
from forge_ci.static_commands import markdown, mermaid, validator
from forge_ci.static_policy import verify_static_policy


def plan(engine: Path, registry: Path, repository: str, root: Path) -> list[list[str]]:
    """Resolve the trusted hosted documentation and size policy."""
    module_root, docs, exceptions = static_profile(registry, repository)
    source = root / module_root
    if source.resolve() != source or not source.is_relative_to(root):
        raise ValueError("Unsafe hosted module root")
    if not source.is_dir():
        raise ValueError("Missing hosted module root")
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
        exception_file = root / "forge-ci-exceptions.toml"
        if exception_file.is_symlink() or not exception_file.is_file():
            raise ValueError("Unsafe or missing hosted module exceptions")
        size.extend(["--exceptions", str(exception_file)])
    commands.append(size)
    return commands


def main() -> int:
    """Run all independent hosted static checks."""
    engine = Path(__file__).resolve().parents[1]
    registry = Path(
        os.environ.get("FORGE_CI_REGISTRY", str(engine / "repositories.toml"))
    )
    root = Path.cwd()
    repository = sys.argv[1]
    try:
        verify_static_policy(root, *static_profile(registry, repository))
        commands = plan(engine, registry, repository, root)
    except (OSError, ValueError, TypeError) as exc:
        print(f"Hosted static policy rejected: {exc}", file=sys.stderr)
        return 1
    status = 0
    for command in commands:
        if subprocess.run(command, check=False).returncode:
            status = 1
    return status
