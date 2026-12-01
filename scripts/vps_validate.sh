#!/usr/bin/env bash
# Independent read-only validation pilot. Never publish GitHub status or changes.
set -euo pipefail
repo=$1
branch=$2
revision=$3
case "$repo" in
    OpenRoadCode|libSDRForge|libMusicForge|libNetworkForge) ;;
    *) exit 2 ;;
esac
git check-ref-format "refs/heads/$branch" || exit 2
[[ "$revision" =~ ^[0-9a-f]{40}$ ]] || exit 2
base=/srv/forge-ci
mountpoint -q /srv/forge-ci || exit 2
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
work=$(mktemp -d "$base/work/independent.XXXXXXXX")
name="forge-vps-${work##*.}"
cleanup() {
    podman --cgroup-manager=cgroupfs rm -f "$name" >/dev/null 2>&1 || true
    rm -rf -- "$work"
}
trap cleanup EXIT
trap 'exit 2' TERM INT
export GIT_TERMINAL_PROMPT=0
git init -q "$work/source" || exit 2
git -C "$work/source" remote add origin "https://github.com/markisrt4/$repo.git"
git -C "$work/source" -c core.hooksPath=/dev/null fetch --depth 1 --no-tags origin "$revision" || exit 2
git -C "$work/source" -c core.hooksPath=/dev/null checkout --detach FETCH_HEAD || exit 2
test "$(git -C "$work/source" rev-parse HEAD)" = "$revision" || exit 2
image="localhost/forge-validation:${repo,,}"
podman --cgroup-manager=cgroupfs image exists "$image" || {
    echo "Missing provisioned validation image: $image" >&2
    exit 2
}
image=$(podman --cgroup-manager=cgroupfs image inspect --format '{{.Id}}' "$image") || exit 2
parent=$(cut -d: -f3 /proc/self/cgroup)
[[ "$parent" == /system.slice/forge-ci-worker.service/* ]] || exit 2
test "$(cat /sys/fs/cgroup/system.slice/forge-ci-worker.service/memory.max)" = 1073741824 || exit 2
status=0
podman --cgroup-manager=cgroupfs run --rm --name "$name" --pull=never \
    --timeout=6900 --network=none --read-only --cap-drop=ALL --security-opt=no-new-privileges \
    --pids-limit=128 --memory=768m --cpus=1 --cgroup-parent=/system.slice/forge-ci-worker.service \
    --userns=keep-id --tmpfs /tmp:rw,nosuid,nodev,size=256m \
    --volume "$work/source:/source:rw" --volume "$engine:/engine:ro" \
    --workdir /source "$image" bash /engine/scripts/vps_pilot_gate.sh "$repo" || status=$?
case "$status" in
    0) ;;
    1) echo "Validation diagnostics failed"; exit 1 ;;
    *) echo "Independent container error: $status"; exit 2 ;;
esac
echo "Pilot completed; full matrix and specialized coverage not yet certified."
# Fail closed: pilot success is not full validation success.
exit 2
