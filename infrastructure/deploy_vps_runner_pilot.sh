#!/usr/bin/env bash
# Install the pilot only during a controlled offline window.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
unit=${1:?Specify the existing runner service}
[[ "$unit" =~ ^actions[.]runner[.][a-zA-Z0-9_.-]+[.]service$ ]]
[[ ${FORGE_OFFLINE_MAINTENANCE:-} == confirmed ]]
[[ -z $(git status --porcelain --untracked-files=no) ]]
sudo -v
mountpoint -q /srv/forge-ci
for service in "$unit" forge-ci-worker.service forge-ci-webhook.service; do
    state=$(sudo systemctl show "$service" -p ActiveState --value)
    [[ "$state" == inactive || "$state" == failed ]] || {
        echo "Drain and stop $service first" >&2
        exit 1
    }
done
# Do not remove the existing conflict or replace an unrelated hook.
conflicts=$(sudo systemctl show forge-ci-worker.service -p Conflicts --value)
[[ " $conflicts " == *" $unit "* ]] || {
    echo "Existing service conflict required for pilot" >&2
    exit 1
}
environment=$(sudo systemctl show "$unit" -p Environment --value)
[[ "$environment" != *ACTIONS_RUNNER_HOOK_JOB_STARTED=* ]] || {
    echo "Existing job hook requires manual review" >&2
    exit 1
}
sudo bash infrastructure/init_vps_storage_lock.sh
source infrastructure/vps_storage_lock.sh
forge_workload_lock try-exclusive
forge_storage_lock try-exclusive
uid=$(id -u forge-ci)
running=$(cd / && sudo -u forge-ci -H env \
    XDG_RUNTIME_DIR="/run/user/$uid" \
    DBUS_SESSION_BUS_ADDRESS="unix:path=/run/user/$uid/bus" \
    podman ps -aq)
[[ -z "$running" ]] || { echo "Existing containers prevent deployment" >&2; exit 1; }
# Keep the installed pilot separate from the service-owned checkout.
target=/opt/forge-ci-runner
dropin="/etc/systemd/system/$unit.d"
sudo install -d -m 0755 "$target" "$dropin"
[[ ! -e "$dropin/forge-coordination.conf" ]] || exit 1
sudo install -m 0644 infrastructure/runner_job_lock.py infrastructure/runner_cgroup.py "$target/"
sudo install -m 0755 infrastructure/deployment/runner-job-started.sh "$target/"
sudo install -m 0644 infrastructure/deployment/runner-coordination.conf "$dropin/forge-coordination.conf"
if ! sudo systemctl daemon-reload || ! sudo systemd-analyze verify "$unit"; then
    sudo rm -f "$dropin/forge-coordination.conf"
    sudo systemctl daemon-reload
    exit 1
fi
echo "Pilot installed; services remain stopped. Existing conflict preserved."
echo "Rollback: remove only $dropin/forge-coordination.conf and daemon-reload while offline."
