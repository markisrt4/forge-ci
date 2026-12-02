#!/usr/bin/env bash
# Recover persistent admission markers after an administrator drains the host.
set -euo pipefail
cd /
[[ $EUID -eq 0 && ${FORGE_OFFLINE_MAINTENANCE:-} == confirmed ]]
[[ ${FORGE_DESCENDANTS_VERIFIED:-} == confirmed ]]
mountpoint -q /srv/forge-ci
root=/var/lib/forge-ci-locks
[[ -d "$root/admission" && ! -L "$root/admission" ]]
# Deliberately bypass marker rejection, but never bypass the actual locks.
exec 7<"$root/workload.lock"
flock -xn 7
exec 8<"$root/storage.lock"
flock -xn 8
units=$(systemctl list-units --all --type=service --no-legend --plain 'actions.runner.*.service' 'forge-ci-worker.service' 'forge-ci-webhook.service')
while read -r unit _; do
    [[ -n $unit ]] || continue
    state=$(systemctl show "$unit" -p ActiveState --value)
    [[ $state == inactive || $state == failed ]] || exit 1
done <<< "$units"
account=$(getent passwd forge-ci)
IFS=: read -r _ _ uid _ _ home _ <<< "$account"
[[ -n $home && $uid =~ ^[0-9]+$ ]]
runtime="/run/user/$uid"
containers=$(runuser -u forge-ci -- env HOME="$home" XDG_RUNTIME_DIR="$runtime" DBUS_SESSION_BUS_ADDRESS="unix:path=$runtime/bus" podman ps -aq)
[[ -z $containers ]] || { echo "Containers remain; inspect before reconciliation" >&2; exit 1; }
for name in runner.pending independent.pending; do
    marker="$root/admission/$name"
    if [[ -e $marker || -L $marker ]]; then
        [[ -d $marker && ! -L $marker ]]
        rmdir -- "$marker"
    fi
done
echo "Admission markers reconciled; no workspaces or images deleted."
