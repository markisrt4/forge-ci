"""Report a deterministic quality environment fingerprint without network access."""

import hashlib
import json
import sys
from importlib import metadata
from pathlib import Path


def main() -> int:
    """Print interpreter, installed distributions and repository configuration digest."""
    packages = sorted(
        (dist.metadata["Name"].lower(), dist.version)
        for dist in metadata.distributions()
        if dist.metadata["Name"]
    )
    configuration = {}
    for name in ("pyproject.toml", "forge-ci.toml"):
        path = Path(name)
        if path.is_file():
            configuration[name] = hashlib.sha256(path.read_bytes()).hexdigest()
    payload = {
        "python": sys.version,
        "prefix": sys.prefix,
        "packages": packages,
        "configuration": configuration,
    }
    digest = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    print(f"Python: {sys.executable}")
    print(f"Environment fingerprint: {digest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
