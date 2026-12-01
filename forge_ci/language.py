"""Identify repository quality pipelines without executing project code."""

from pathlib import Path
import tomllib


def repository_language(root: Path) -> str:
    """Return the configured language, rejecting unsupported schemas."""
    with (root / "forge-ci.toml").open("rb") as stream:
        config = tomllib.load(stream)
    if type(config.get("schema_version")) is not int or config["schema_version"] != 1:
        raise ValueError("Unsupported repository configuration schema")
    language = config.get("language")
    if not isinstance(language, str) or language not in {"python", "c", "cpp", "mixed"}:
        raise ValueError("Unsupported repository language")
    return language
