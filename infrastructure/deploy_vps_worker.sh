#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
target=/opt/forge-ci-independent
base=/srv/forge-ci
echo "=== Deployment preflight ==="
mountpoint -q /srv/forge-ci || {
    echo "Required storage mount unavailable" >&2
    exit 1
}
sudo -v
(cd / && sudo -u forge-ci -H "$base/venvs/quality/bin/python" --version) || {
    echo "Worker quality Python unavailable: $base/venvs/quality/bin/python" >&2
    exit 1
}
changes=$(git status --porcelain --untracked-files=no)
if [[ -n "$changes" ]]; then
    echo "Deployment requires a clean tracked working tree:" >&2
    printf '%s\n' "$changes" >&2
    exit 1
fi
echo "Deployment preflight passed"
for script in infrastructure/vps_validate.sh infrastructure/vps_pilot_gate.sh scripts/static_gate.sh scripts/specialized_gate.sh infrastructure/vps_matrix.sh infrastructure/deployment/forge-vps-admin; do
    bash -n "$script"
done
sudo bash infrastructure/init_vps_storage_lock.sh
# Installation must not implicitly stop the production runner.
if [[ ${FORGE_INSTALL_ONLY:-0} != 1 ]]; then
    conflicts=$(sudo systemctl show forge-ci-worker.service -p Conflicts --value)
    for unit in $conflicts; do
        if [[ "$unit" == actions.runner.*.service ]] && sudo systemctl is-active --quiet "$unit"; then
            echo "Runner active; use FORGE_INSTALL_ONLY=1 or drain it first" >&2
            exit 1
        fi
    done
fi
sudo systemctl stop forge-ci-worker.service
sudo install -d -m 0755 "$target/webhook" "$target/scripts" "$target/forge_ci" "$target/infrastructure" "$target/forge_ci_engine"
sudo install -m 0644 webhook/{admin,worker,job_queue,worker_lock}.py "$target/webhook/"
sudo install -m 0755 infrastructure/{vps_validate,vps_pilot_gate,vps_matrix,vps_storage_lock}.sh "$target/infrastructure/"
sudo install -m 0755 scripts/{static_gate,specialized_gate}.sh "$target/scripts/"
sudo install -m 0644 forge_ci_engine/{check_docstrings,check_markdown_links,check_mermaid_legends}.py "$target/forge_ci_engine/"
sudo install -m 0644 forge_ci/*.py "$target/forge_ci/"
sudo install -m 0644 pyproject.toml repositories.toml "$target/"
sudo install -m 0644 forge_ci_engine/install_quality_doxygen.sh "$target/forge_ci_engine/"
git rev-parse HEAD | sudo tee "$target/REVISION" >/dev/null
sudo install -m 0755 infrastructure/deployment/forge-vps-admin /usr/local/bin/forge-vps-admin
sudo install -m 0644 infrastructure/deployment/forge-ci-worker.service /etc/systemd/system/
sudo systemctl daemon-reload
if [[ ${FORGE_INSTALL_ONLY:-0} != 1 ]]; then
    sudo systemctl start forge-ci-worker.service
    sudo systemctl is-active forge-ci-worker.service
fi
echo "Deployed revision: $(git rev-parse HEAD)"
