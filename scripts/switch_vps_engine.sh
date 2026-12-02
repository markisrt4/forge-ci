#!/usr/bin/env bash
# Explicit offline engine handoff. Never stop a busy engine automatically.
set -euo pipefail
runner=${1:?Existing runner service required}
mode=${2:?Specify runner or independent}
[[ "$runner" =~ ^actions[.]runner[.][a-zA-Z0-9_.-]+[.]service$ ]]
case "$mode" in
    runner) target=$runner; other=forge-ci-worker.service ;;
    independent) target=forge-ci-worker.service; other=$runner ;;
    *) exit 2 ;;
esac
[[ ${FORGE_OFFLINE_MAINTENANCE:-} == confirmed ]]
sudo -v
conflicts=$(sudo systemctl show forge-ci-worker.service -p Conflicts --value)
[[ " $conflicts " == *" $runner "* ]] || {
    echo "Required service conflict missing" >&2
    exit 1
}
for unit in "$runner" forge-ci-worker.service; do
    state=$(sudo systemctl show "$unit" -p ActiveState --value)
    [[ "$state" == inactive || "$state" == failed ]] || {
        echo "Drain and stop $unit before handoff" >&2
        exit 1
    }
done
source "$(dirname "${BASH_SOURCE[0]}")/vps_storage_lock.sh"
forge_workload_lock try-exclusive
forge_storage_lock try-exclusive
running=$(cd / && sudo -u forge-ci -H podman ps -q)
[[ -z "$running" ]] || { echo "Containers still running" >&2; exit 1; }
# Release before startup: the selected engine may immediately need these locks.
exec 8<&- 7<&-
sudo systemctl start "$target"
sudo systemctl is-active "$target"
if sudo systemctl is-active --quiet "$other"; then
    echo "Unexpected simultaneous engines" >&2
    exit 1
fi
echo "Selected engine: $mode"
