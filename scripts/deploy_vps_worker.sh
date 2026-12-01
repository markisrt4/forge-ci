#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
target=/opt/forge-ci-independent
base=/mnt/HC_Volume_102785261/forge-ci
mountpoint -q /mnt/HC_Volume_102785261
test -x "$base/venvs/quality/bin/python"
test -z "$(git status --porcelain --untracked-files=no)"
for script in scripts/vps_validate.sh scripts/vps_pilot_gate.sh deployment/forge-vps-admin; do
    bash -n "$script"
done
sudo -v
sudo systemctl stop forge-ci-worker.service
sudo install -d -m 0755 "$target/webhook" "$target/scripts"
sudo install -m 0644 webhook/{admin,worker,job_queue,worker_lock}.py "$target/webhook/"
sudo install -m 0755 scripts/{vps_validate,vps_pilot_gate}.sh "$target/scripts/"
sudo install -m 0755 deployment/forge-vps-admin /usr/local/bin/forge-vps-admin
sudo install -m 0644 deployment/forge-ci-worker.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl start forge-ci-worker.service
sudo systemctl is-active forge-ci-worker.service
echo "Deployed revision: $(git rev-parse HEAD)"
