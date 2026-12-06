#!/usr/bin/env bash
set -euo pipefail
: "${FORGE_CI_OWNER:?Set the consumer repository owner}"
[[ "$FORGE_CI_OWNER" =~ ^[A-Za-z0-9-]+$ ]]
cd "$(dirname "${BASH_SOURCE[0]}")/.."
sudo -v
for script in infrastructure/*vps*.sh scripts/static_gate.sh scripts/specialized_gate.sh; do
    bash -n "$script"
done
for repo in libNetworkForge libMusicForge libSDRForge OpenRoadCode; do
    branch=main
    [[ "$repo" != OpenRoadCode ]] || branch=master
    revision=$(git ls-remote --exit-code "git@github.com:$FORGE_CI_OWNER/$repo.git" "refs/heads/$branch" | cut -f1)
    [[ "$revision" =~ ^[0-9a-f]{40}$ ]] || exit 2
    bash infrastructure/provision_vps_matrix.sh "$repo" "$revision"
done
bash infrastructure/check_vps_matrix.sh
bash infrastructure/deploy_vps_worker.sh
echo "Matrix deployed; certification remains disabled pending runtime verification."
