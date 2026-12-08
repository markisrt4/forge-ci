"""Compare consumer static policy with trusted hosted constraints."""

import tomllib
from pathlib import Path

from forge_ci.policy import DEFAULT_MODULE_LIMIT


def verify_static_policy(
    root: Path, module_root: str, docs: str, exceptions: str
) -> None:
    """Reject consumer policy drift before executing trusted hosted validators."""
    config_path = root / "forge-ci.toml"
    if config_path.is_symlink() or not config_path.is_file():
        raise ValueError("Unsafe or missing consumer configuration")
    with config_path.open("rb") as stream:
        config = tomllib.load(stream)
    quality = config.get("quality", {})
    documentation = config.get("documentation", {})
    expected_docstrings = module_root if docs == "docstrings" else None
    expected_exceptions = "forge-ci-exceptions.toml" if exceptions == "true" else None
    expected = {
        "module_root": module_root,
        "max_module_lines": DEFAULT_MODULE_LIMIT,
        "module_exceptions": expected_exceptions,
    }
    for key, value in expected.items():
        actual = quality.get(
            key, DEFAULT_MODULE_LIMIT if key == "max_module_lines" else None
        )
        if actual != value:
            raise ValueError(f"Static policy mismatch: quality.{key}")
    if "module_roots" in quality:
        raise ValueError("Static policy mismatch: multiple module roots")
    if config.get("doxygen_root") != expected_docstrings:
        raise ValueError("Static policy mismatch: doxygen_root")
    if documentation.get("interface_contracts", False) is not (docs == "interfaces"):
        raise ValueError("Static policy mismatch: interface_contracts")
    if (
        documentation.get("markdown_links") is not True
        or documentation.get("mermaid_legends") is not True
        or documentation.get("mermaid_legend_class") != "forge-diagram-legend"
    ):
        raise ValueError("Static policy mismatch: Markdown or Mermaid")
    stages = quality.get("stages", [])
    if not isinstance(stages, list) or not {"docs", "size"}.issubset(stages):
        raise ValueError("Static policy mismatch: required validation stages")
