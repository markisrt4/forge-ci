#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
mountpoint -q /srv/forge-ci
[[ -z $(git status --porcelain --untracked-files=no) ]] || {
    echo "Deployment requires a clean tracked checkout" >&2; exit 1;
}
bash -n infrastructure/vps_maintenance.sh
sudo bash infrastructure/init_vps_storage_lock.sh
sudo install -m 0644 infrastructure/vps_storage_lock.sh /usr/local/sbin/forge-ci-storage-lock.sh
sudo install -m 0755 infrastructure/vps_maintenance.sh /usr/local/sbin/forge-ci-maintenance
sudo install -m 0644 infrastructure/deployment/forge-ci-maintenance.{service,timer} /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start forge-ci-maintenance.service
sudo systemctl enable --now forge-ci-maintenance.timer
sudo systemctl list-timers forge-ci-maintenance.timer --no-pager
