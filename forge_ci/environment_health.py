"""Report a deterministic quality environment fingerprint without network access."""

import argparse
import hashlib
import json
import sys
import tomllib
from importlib import metadata
from pathlib import Path


def fingerprint(root: Path) -> str:
    """Hash installed distributions and repository configuration."""
    packages = sorted(
        (
            dist.metadata["Name"].lower(),
            dist.version,
            hashlib.sha256(
                (dist.read_text("direct_url.json") or "").encode()
            ).hexdigest(),
        )
        for dist in metadata.distributions()
        if dist.metadata["Name"]
    )
    configuration = {}
    names = ["pyproject.toml", "forge-ci.toml"]
    policy = root / "forge-ci.toml"
    if policy.is_file():
        with policy.open("rb") as stream:
            constraints = tomllib.load(stream).get("environment", {}).get("constraints")
        if isinstance(constraints, str):
            target = (root / constraints).resolve()
            if target.is_relative_to(root.resolve()) and target.is_file():
                names.append(constraints)
    for name in names:
        path = root / name
        if path.is_file():
            configuration[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    payload = {
        "python": sys.version,
        "prefix": sys.prefix,
        "packages": packages,
        "configuration": configuration,
    }
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()


def main() -> int:
    """Report drift or explicitly record a successfully provisioned environment."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    root = Path.cwd()
    digest = fingerprint(root)
    key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()
    baseline = Path(sys.prefix) / f".forge-environment-{key}.sha256"
    if args.record:
        if sys.prefix == sys.base_prefix:
            parser.error("Recording requires a dedicated virtual environment")
        baseline.write_text(digest + "\n", encoding="utf-8")
        print("Environment baseline recorded.")
    elif baseline.is_file():
        if baseline.read_text().strip() != digest:
            print("Environment drift detected; review forge-ci doctor and setup-tools.")
        else:
            print("Environment matches provisioning baseline.")
    else:
        print("No provisioning baseline; run forge-ci setup-tools.")
    print(f"Python: {sys.executable}")
    print(f"Environment fingerprint: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
