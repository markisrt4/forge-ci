#!/usr/bin/env bash
# Shared static validation entry point; run from the target repository.
set -euo pipefail
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
repo=$1
profile=$(python3 -I "$engine/forge_ci/registry.py" "${FORGE_CI_REGISTRY:-$engine/repositories.toml}" --static "$repo")
IFS=$'\t' read -r module_root docs exceptions <<< "$profile"
status=0
run_validator() {
    python3 -I -B "$@" || status=1
}
case "$docs" in
    docstrings)
        run_validator "$engine/forge_ci_engine/check_docstrings.py" --root "$module_root" ;;
    none) ;;
    interfaces)
        run_validator "$engine/forge_ci/interface_docs.py" --root "$PWD" ;;
esac
run_validator "$engine/forge_ci_engine/check_markdown_links.py" --root "$PWD"
run_validator "$engine/forge_ci_engine/check_mermaid_legends.py" --root "$PWD" --legend-class forge-diagram-legend
size_args=(--root "$module_root" --max-lines 500)
if [[ "$exceptions" == true ]]; then
    size_args+=(--exceptions forge-ci-exceptions.toml)
fi
run_validator "$engine/forge_ci/module_size.py" "${size_args[@]}"
exit "$status"
