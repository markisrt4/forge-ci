#!/usr/bin/env bash
# Shared static validation entry point; run from the target repository.
set -euo pipefail
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
repo=$1
case "$repo" in
    libSDRForge) module_root=src/sdrforge ;;
    libMusicForge) module_root=src/musicforge ;;
    libNetworkForge) module_root=src/networkforge ;;
    libWeatherForge) module_root=src/weatherforge ;;
    OpenRoadCode) module_root=apps/orcUi ;;
    *) exit 2 ;;
esac
status=0
run_validator() {
    python3 -I -B "$@" || status=1
}
case "$repo" in
    libSDRForge|libMusicForge)
        run_validator "$engine/forge_ci_engine/check_docstrings.py" --root "$module_root" ;;
    libWeatherForge) ;;
    *)
        run_validator "$engine/forge_ci/interface_docs.py" --root "$PWD" ;;
esac
run_validator "$engine/forge_ci_engine/check_markdown_links.py" --root "$PWD"
run_validator "$engine/forge_ci_engine/check_mermaid_legends.py" --root "$PWD" --legend-class forge-diagram-legend
size_args=(--root "$module_root" --max-lines 500)
case "$repo" in
    libSDRForge|OpenRoadCode) size_args+=(--exceptions forge-ci-exceptions.toml) ;;
esac
run_validator "$engine/forge_ci/module_size.py" "${size_args[@]}"
exit "$status"
