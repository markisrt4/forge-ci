#!/usr/bin/env bash
set -euo pipefail
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
for repo in libNetworkForge libMusicForge libSDRForge OpenRoadCode; do
    matrix=$(bash "$engine/vps_matrix.sh" "$repo")
    while read -r version image; do
        echo "Checking $repo Python $version"
        (cd / && sudo -u forge-ci -H podman run --rm --pull=never --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges --memory=256m --pids-limit=64 --entrypoint /opt/quality/bin/python "$image" -I -c 'import sys, importlib.metadata as m; assert ".".join(map(str, sys.version_info[:2])) == sys.argv[1]; assert m.version("mypy") == "2.4.1"; assert m.version("ruff") == "0.17.6"; from forge_ci.cli import main' "$version")
    done <<< "$matrix"
done
