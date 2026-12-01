#!/usr/bin/env bash
set -euo pipefail
repo=${1:?Repository required}
version=${2:?Python version required}
revision=${3:?Exact revision required}
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
matrix=$(bash "$engine/vps_matrix.sh" "$repo")
grep -q "^$version " <<< "$matrix" || exit 2
[[ "$revision" =~ ^[0-9a-f]{40}$ ]] || exit 2
mountpoint -q /srv/forge-ci
cd /
sudo -u forge-ci -H bash -s -- "$repo" "$version" "$revision" <<'REMOTE'
set -euo pipefail
repo=$1
version=$2
revision=$3
work=$(mktemp -d /srv/forge-ci/work/base-build.XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
export GIT_TERMINAL_PROMPT=0
git init -q "$work/source"
git -C "$work/source" fetch --depth 1 "https://github.com/markisrt4/$repo.git" "$revision"
git -C "$work/source" checkout --detach FETCH_HEAD
test "$(git -C "$work/source" rev-parse HEAD)" = "$revision"
rm -rf "$work/source/.git"
setup=scripts/setup_quality_env.sh
case "$repo" in
    OpenRoadCode|libNetworkForge) setup=ci/setup_quality_env.sh ;;
esac
cat > "$work/Containerfile" <<EOF
FROM docker.io/library/python:$version-slim
RUN apt-get update && apt-get install -y --no-install-recommends bash git curl ca-certificates build-essential pkg-config && rm -rf /var/lib/apt/lists/*
COPY source /source
WORKDIR /source
ENV QUALITY_SKIP_DOXYGEN=1
RUN bash $setup
RUN ln -s /source/.venv-quality /opt/quality
RUN /opt/quality/bin/python -m pip check
EOF
podman build --pull=missing --memory=768m --cpu-period=100000 --cpu-quota=100000 --tag "localhost/forge-types-cache:${repo,,}-py$version" "$work"
REMOTE
