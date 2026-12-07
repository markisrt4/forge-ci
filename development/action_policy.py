"""Audit external action references against a reviewed version manifest."""

import re
import tomllib
from pathlib import Path

REFERENCE = re.compile(
    r"""^\s*(?:-\s*)?uses:\s*['"]?([^\s'"#]+)""", re.MULTILINE
)


def violations(root: Path) -> list[str]:
    """Report unapproved action versions across workflows and composites."""
    with (root / "action-versions.toml").open("rb") as stream:
        approved = tomllib.load(stream)["actions"]
    errors = []
    for path in sorted((root / ".github").rglob("*")):
        if path.suffix not in {".yml", ".yaml"} or not path.is_file():
            continue
        for reference in REFERENCE.findall(path.read_text(encoding="utf-8")):
            if reference.startswith("./"):
                continue
            action, _, version = reference.rpartition("@")
            if version not in approved.get(action, []):
                errors.append(f"{path.relative_to(root)}: {reference}")
    return errors


def main() -> int:
    """Print all policy violations and fail closed."""
    errors = violations(Path(__file__).resolve().parents[1])
    for error in errors:
        print(error)
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
