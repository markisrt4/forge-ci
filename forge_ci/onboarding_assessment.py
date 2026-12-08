"""Assess repository standards without running untrusted consumer code."""

from __future__ import annotations

import argparse
import json
import tomllib
from pathlib import Path
from typing import Any
from urllib.parse import unquote, urlsplit

from forge_ci_engine import check_markdown_links
from forge_ci_engine.check_docstrings import documentation_errors, documentation_fixes
from forge_ci_engine.check_mermaid_legends import has_legend, iter_markdown


def _finding(rule: str, detail: str, *, fixable: bool = False) -> dict[str, object]:
    """Represent one actionable standards violation."""
    return {"rule": rule, "detail": detail, "automatic": fixable}


def assess(
    checkout: Path,
    *,
    module_root: str | None = None,
    docs: str | None = None,
) -> dict[str, Any]:
    """Read a checkout and classify applicable gates and safe documentation edits."""
    root = checkout.resolve()
    if not root.is_dir():
        raise ValueError("Checkout does not exist")
    config_path = root / "forge-ci.toml"
    config: dict[str, Any] = {}
    if config_path.is_file():
        config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    quality = config.get("quality", {})
    documentation = config.get("documentation", {})
    if not isinstance(quality, dict) or not isinstance(documentation, dict):
        raise ValueError("Invalid consumer configuration tables")
    language = config.get(
        "language", "python" if (root / "pyproject.toml").exists() else "unknown"
    )
    if language not in {"python", "c", "cpp", "mixed", "unknown"}:
        raise ValueError("Unsupported language")
    source = module_root or quality.get("module_root") or config.get("doxygen_root")
    if not isinstance(source, str):
        source = None
    if docs is not None:
        docs_mode = docs
    elif config.get("doxygen_root"):
        docs_mode = "docstrings"
    elif documentation.get("interface_contracts"):
        docs_mode = "interfaces"
    else:
        docs_mode = "none"
    if docs_mode not in {"docstrings", "interfaces", "none"}:
        raise ValueError("Unsupported documentation mode")
    rules = [
        "markdown_links",
        "mermaid_legends",
        "module_size",
        "dependency_provisioning",
        "CI_workflows",
    ]
    if language in {"python", "mixed"}:
        rules += ["ruff_check", "ruff_format", "mypy_strict", "pytest", "package_build"]
        if docs_mode == "docstrings":
            rules += ["doxygen_docstrings"]
        elif docs_mode == "interfaces":
            rules += ["interface_contracts"]
    if language in {"c", "cpp", "mixed"}:
        rules += [
            "native_format",
            "native_static_analysis",
            "native_build",
            "native_tests",
            "native_docs",
        ]
    findings: list[dict[str, object]] = []
    if not config_path.is_file():
        findings.append(_finding("configuration", "Missing forge-ci.toml"))
    if language in {"python", "mixed"} and not (root / "pyproject.toml").is_file():
        findings.append(_finding("dependency_provisioning", "Missing pyproject.toml"))
    if not (root / ".github/workflows/forge-quality.yml").is_file():
        findings.append(_finding("CI_workflows", "Missing shared quality workflow"))
    if language in {"c", "cpp", "mixed"}:
        native = config.get("native", {})
        if not isinstance(native, dict) or not native.get("source_roots"):
            findings.append(_finding("native_configuration", "Missing native source roots"))
    if language in {"python", "mixed"} and docs_mode == "docstrings" and not source:
        findings.append(_finding("module_root", "Doxygen checks require a source root"))
    if language in {"python", "mixed"} and source:
        target = (root / source).resolve()
        if not target.is_relative_to(root) or not target.is_dir():
            findings.append(_finding("module_root", f"Invalid module root: {source}"))
        elif docs_mode == "docstrings":
            existing_errors = documentation_errors(target)
            proposed = {
                path: documentation_fixes(path, root=target)
                for path in sorted(target.rglob("*.py"))
            }
            revised_errors = set(documentation_errors(target, proposed=proposed))
            for error in existing_errors:
                findings.append(
                    _finding(
                        "doxygen_docstrings", error, fixable=error not in revised_errors
                    )
                )
    legend_class = documentation.get("mermaid_legend_class", "forge-diagram-legend")
    if not isinstance(legend_class, str) or not legend_class.strip():
        raise ValueError("Invalid Mermaid legend class")
    for path in iter_markdown(root):
        content = path.read_text(encoding="utf-8")
        if "```mermaid" in content and not has_legend(content, legend_class):
            findings.append(
                _finding(
                    "mermaid_legends",
                    f"{path.relative_to(root)}: missing {legend_class}",
                )
            )
    for path in iter_markdown(root):
        markdown = path.read_text(encoding="utf-8")
        for destination in check_markdown_links._destinations(markdown):
            candidate = check_markdown_links._strip_optional_title(destination)
            parsed = urlsplit(candidate)
            if parsed.scheme or parsed.netloc or candidate.startswith(
                ("mailto:", "tel:")
            ):
                continue
            target = (
                root / unquote(parsed.path).lstrip("/")
                if parsed.path.startswith("/")
                else path.parent / unquote(parsed.path)
            ).resolve()
            if not parsed.path:
                target = path.resolve()
            anchor = unquote(parsed.fragment)
            if not target.is_relative_to(root) or not target.exists():
                findings.append(
                    _finding(
                        "markdown_links",
                        f"{path.relative_to(root)}: invalid link {destination}",
                    )
                )
            elif anchor and target.suffix.lower() == ".md":
                if anchor not in check_markdown_links._markdown_anchors(target):
                    findings.append(
                        _finding(
                            "markdown_links",
                            f"{path.relative_to(root)}: missing anchor {destination}",
                        )
                    )
    return {
        "checkout": str(root),
        "language": language,
        "profile": config.get("profile", "unspecified"),
        "documentation": docs_mode,
        "requirements": rules,
        "findings": findings,
        "summary": {
            "violations": len(findings),
            "automatically_correctable": sum(bool(x["automatic"]) for x in findings),
            "semantic_review": sum(not bool(x["automatic"]) for x in findings),
        },
        "certified": False,
    }


def main(arguments: list[str] | None = None) -> int:
    """Print a machine-readable assessment and use nonzero status for findings."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("--module-root")
    parser.add_argument("--docs", choices=("docstrings", "interfaces", "none"))
    args = parser.parse_args(arguments)
    report = assess(args.checkout, module_root=args.module_root, docs=args.docs)
    print(json.dumps(report, indent=2, sort_keys=True))
    return int(bool(report["findings"]))


if __name__ == "__main__":
    raise SystemExit(main())
