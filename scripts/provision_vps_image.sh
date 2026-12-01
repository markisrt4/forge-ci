#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
    libnetworkforge|libmusicforge|libsdrforge|openroadcode) repo=$1 ;;
    *) echo "Specify a supported lowercase repository name" >&2; exit 2 ;;
esac
base=/mnt/HC_Volume_102785261/forge-ci
mountpoint -q /mnt/HC_Volume_102785261
cd /mnt/HC_Volume_102785261
sudo -u forge-ci -H bash -s -- "$base" "$repo" <<'REMOTE'
set -euo pipefail
base=$1
repo=$2
source="localhost/forge-types-cache:$repo"
target="localhost/forge-validation:$repo"
podman image exists "$source" || {
    echo "Missing cached base image: $source" >&2
    exit 2
}
work=$(mktemp -d "$base/work/image-build.XXXXXXXX")
trap 'rm -rf -- "$work"' EXIT
version=0.8.1
wheel="forge_ci-${version}-py3-none-any.whl"
release="https://github.com/markisrt4/forge-ci-dist/releases/download/v$version"
for asset in "$wheel" SHA256SUMS; do
    echo "Downloading verified release asset: $asset"
    curl --fail --silent --show-error --location --retry 3 --retry-all-errors \
        --retry-max-time 180 --connect-timeout 15 --max-time 120 \
        --header "Cache-Control: no-cache" \
        "$release/$asset?download=$(date +%s%N)" --output "$work/$asset"
done
(
    cd "$work"
    grep -F "  $wheel" SHA256SUMS | sha256sum -c -
)
cat > "$work/Containerfile" <<EOF
FROM $source
COPY $wheel /tmp/$wheel
RUN /opt/quality/bin/python -m pip install --no-index --no-deps --force-reinstall /tmp/$wheel && rm /tmp/$wheel
RUN /opt/quality/bin/python -I -c "from forge_ci.cli import main; from importlib.metadata import version; assert version('forge-ci') == '$version'"
RUN /opt/quality/bin/python -m pip install --no-cache-dir setuptools==80.9.0 wheel==0.45.1
RUN /opt/quality/bin/python -m pip check
RUN /opt/quality/bin/python -I -c "import setuptools.build_meta; import wheel"
EOF
case "$repo" in
    openroadcode)
        cat >> "$work/Containerfile" <<'EOF'
RUN apt-get update && apt-get install -y --no-install-recommends tk8.6 xvfb xauth && rm -rf /var/lib/apt/lists/*
RUN /opt/quality/bin/python -I -c "import tkinter"
RUN xvfb-run -a /opt/quality/bin/python -I -c "import tkinter; root = tkinter.Tk(); root.destroy()"
EOF
        ;;
esac
podman build --pull=never --tag "$target" --file "$work/Containerfile" "$work"
podman image inspect "$target" --format '{{.Id}} {{.Size}}'
REMOTE
