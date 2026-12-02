#!/usr/bin/env bash
# Report storage and optionally prune dangling images during an offline window.
set -euo pipefail
cd /
base=/srv/forge-ci
mode=${1:---report}
case "$mode" in
    --report|--dry-run|--apply) ;;
    *) echo "Usage: $0 [--report|--dry-run|--apply]" >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || exit 2
mountpoint -q "$base" || { echo "Forge storage not mounted" >&2; exit 1; }
[[ $EUID -eq 0 ]] || { echo "Run as root" >&2; exit 1; }
exec 9>/run/lock/forge-ci-maintenance.lock
flock -n 9 || { echo "Maintenance already running"; exit 1; }
warning=${FORGE_DISK_WARNING:-75}
critical=${FORGE_DISK_CRITICAL:-85}
[[ $warning =~ ^[0-9]{1,2}$ && $critical =~ ^[0-9]{1,2}$ ]] &&
    (( warning > 0 && critical > warning )) || exit 2
podman_as_service() {
    local account home uid runtime
    account=$(getent passwd forge-ci) || return 1
    IFS=: read -r _ _ uid _ _ home _ <<< "$account"
    [[ -n $home && $uid =~ ^[0-9]+$ ]] || return 1
    runtime="/run/user/$uid"
    runuser -u forge-ci -- env HOME="$home" XDG_RUNTIME_DIR="$runtime" \
        DBUS_SESSION_BUS_ADDRESS="unix:path=$runtime/bus" podman "$@"
}
report() {
    df -h / "$base"
    local path usage
    for path in / "$base"; do
        usage=$(df -P "$path" | awk 'NR==2 {gsub(/%/,"",$5); print $5}')
        [[ $usage =~ ^[0-9]+$ ]] || return 1
        if (( usage >= critical )); then
            echo "CRITICAL: $path at $usage%"
        elif (( usage >= warning )); then
            echo "WARNING: $path at $usage%"
        fi
    done
    systemctl list-units --all 'actions.runner.*.service' 'forge-ci-worker.service' 'forge-ci-webhook.service' --no-pager
    podman_as_service system df
    podman_as_service images
    journalctl --disk-usage
}
report
[[ $mode != --report ]] || exit 0
echo "Dangling image candidates (tagged images and volumes are protected):"
podman_as_service images --filter dangling=true --filter until=24h
[[ $mode == --apply ]] || exit 0
# An idle snapshot is not a lock. Require an administrator-controlled offline
# window; never stop services automatically or run cleanup from the timer.
units=$(systemctl list-units --all --type=service --no-legend --plain 'actions.runner.*.service' 'forge-ci-worker.service' 'forge-ci-webhook.service')
while read -r unit _; do
    [[ -n $unit ]] || continue
    state=$(systemctl show "$unit" -p ActiveState --value)
    [[ $state == inactive || $state == failed ]] || {
        echo "Refusing cleanup: $unit is $state" >&2; exit 1;
    }
done <<< "$units"
[[ ${FORGE_OFFLINE_MAINTENANCE:-} == confirmed ]] || {
    echo "Confirm no provisioning or manual validation can start: FORGE_OFFLINE_MAINTENANCE=confirmed" >&2
    exit 1
}
source /usr/local/sbin/forge-ci-storage-lock.sh
forge_workload_lock try-exclusive || { echo "Workload busy; refusing cleanup" >&2; exit 1; }
forge_storage_lock try-exclusive || { echo "Storage busy; refusing cleanup" >&2; exit 1; }
running=$(podman_as_service ps -q)
[[ -z $running ]] || { echo "Containers running; refusing cleanup" >&2; exit 1; }
podman_as_service image prune -f --filter until=24h
report
