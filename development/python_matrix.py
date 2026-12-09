"""Select supported hosted Python minor versions from a consumer manifest."""

import json
import sys
import tomllib
from pathlib import Path

from packaging.specifiers import SpecifierSet


def supported_versions(manifest: Path, repository: str) -> list[str]:
    """Intersect the hosted matrix with the declared Python requirement."""
    with manifest.open("rb") as stream:
        project = tomllib.load(stream).get("project", {})
    requirement = SpecifierSet(project.get("requires-python", ""))
    candidates = ["3.12"] if repository == "OpenRoadCode" else ["3.11", "3.12", "3.13"]
    versions = [version for version in candidates if requirement.contains(version)]
    if not versions:
        raise ValueError(f"No hosted Python versions satisfy {requirement}")
    return versions


if __name__ == "__main__":
    print(json.dumps(supported_versions(Path(sys.argv[1]), sys.argv[2])))
