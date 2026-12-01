#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
sudo -v
for script in scripts/*vps*.sh scripts/static_gate.sh scripts/specialized_gate.sh; do
    bash -n "$script"
done
for repo in libNetworkForge libMusicForge libSDRForge OpenRoadCode; do
    branch=main
    [[ "$repo" != OpenRoadCode ]] || branch=master
    revision=$(git ls-remote --exit-code "https://github.com/markisrt4/$repo.git" "refs/heads/$branch" | cut -f1)
    [[ "$revision" =~ ^[0-9a-f]{40}$ ]] || exit 2
    bash scripts/provision_vps_matrix.sh "$repo" "$revision"
done
bash scripts/check_vps_matrix.sh
bash scripts/deploy_vps_worker.sh
echo "Matrix deployed; certification remains disabled pending runtime verification."
