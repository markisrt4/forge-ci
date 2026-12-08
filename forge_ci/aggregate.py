"""Summarize independent quality stages without losing failure diagnostics."""

from __future__ import annotations


def prerequisite(command: list[str], action: str) -> bool:
    """Identify environment setup commands that block dependent execution."""
    return action in {"setup", "setup-tools"} or any(
        module in command
        for module in (
            "forge_ci.verify_tools",
            "forge_ci.dependencies",
            "forge_ci.revisions",
            "forge_ci.environment_health",
        )
    )


def stage_name(command: list[str]) -> str:
    """Return a readable stage label for an existing command."""
    if command[:2] == ["ruff", "check"]:
        return "Ruff corrections" if "--fix" in command else "Ruff lint"
    if command[:2] == ["ruff", "format"]:
        return "Ruff formatting" if "--check" in command else "Ruff format corrections"
    labels = {
        "mypy": "mypy",
        "pytest": "pytest",
        "build": "Package build",
        "forge_ci.verify_tools": "Tool preflight",
        "forge_ci.dependencies": "Environment preflight",
        "forge_ci.revisions": "Dependency revisions",
        "forge_ci.environment_health": "Environment fingerprint",
        "forge_ci_engine.check_docstrings": "Doxygen contracts",
        "forge_ci.interface_docs": "Interface contracts",
        "forge_ci_engine.check_markdown_links": "Markdown links",
        "forge_ci_engine.check_mermaid_legends": "Mermaid diagrams",
        "forge_ci.module_size": "Module size",
        "forge_ci.doxygen": "Doxygen generation",
        "forge_ci.whitespace": "Git whitespace",
    }
    if "-m" in command:
        index = command.index("-m") + 1
        if index < len(command):
            return labels.get(command[index], command[index])
    return " ".join(command)


def validation_summary(
    results: list[tuple[str, str, float, int | None]], status: int
) -> str:
    """Render stage outcomes and the aggregate exit status."""
    lines = ["Forge CI Validation Summary", "=" * 40]
    for name, outcome, elapsed, code in results:
        detail = "not executed" if code is None else f"exit {code}"
        lines.append(f"{outcome:4}  {name} ({elapsed:.2f}s; {detail})")
    lines.append("=" * 40)
    for label, outcome in (("Passed", "PASS"), ("Failed", "FAIL"), ("Skipped", "SKIP")):
        lines.append(f"{label}: {sum(row[1] == outcome for row in results)}")
    lines.extend(
        [f"Overall result: {'FAILED' if status else 'PASSED'}", f"Exit code: {status}"]
    )
    return "\n".join(lines)
