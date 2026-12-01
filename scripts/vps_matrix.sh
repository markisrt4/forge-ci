#!/usr/bin/env bash
# Shared inventory for independent image provisioning and validation.
set -euo pipefail
case "${1:-}" in
    forge-ci) versions=(3.13) ;;
    OpenRoadCode) versions=(3.12) ;;
    libNetworkForge|libMusicForge|libSDRForge) versions=(3.11 3.12 3.13) ;;
    *) echo "Unsupported repository" >&2; exit 2 ;;
esac
repo=$1
for version in "${versions[@]}"; do
    printf '%s %s\n' "$version" "localhost/forge-validation:${repo,,}-py$version"
done
