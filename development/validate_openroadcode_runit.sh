#!/usr/bin/env bash
# Check the version-controlled runit definitions without invoking the installer.
set -euo pipefail
root=${1:?Specify the OpenRoadCode runit directory}
shopt -s dotglob globstar nullglob
definitions=("$root"/**/run)
if (( ${#definitions[@]} == 0 )); then
    printf 'No runit definitions under %s\n' "$root" >&2
    exit 1
fi
# Required sources mirror SERVICES and the shared logger in install_termux_services.sh.
for service in openroadcode-service-manager openroadcode-message-broker \
    openroadcode-valhalla openroadcode-navigation openroadcode-automotive openroadcode-sdrforge log; do
    if [[ ! -f "$root/$service/run" || -L "$root/$service/run" ]]; then
        printf 'Missing regular runit definition: %s/%s/run\n' "$root" "$service" >&2
        exit 1
    fi
done
for script in "${definitions[@]}"; do
    if [[ ! -f "$script" || -L "$script" ]]; then
        printf 'Expected regular runit definition: %s\n' "$script" >&2
        exit 1
    fi
    bash -n "$script"
done
supervise=$(find "$root" -type d -name supervise -print -quit)
if [[ -n "$supervise" ]]; then
    printf 'Unexpected runit supervise state under %s\n' "$root" >&2
    exit 1
fi
