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
cat > "$work/Containerfile" <<EOF
FROM $source
RUN /opt/quality/bin/python -m pip install --no-cache-dir setuptools==80.9.0 wheel==0.45.1
RUN /opt/quality/bin/python -m pip check
RUN /opt/quality/bin/python -I -c "import setuptools.build_meta; import wheel"
EOF
case "$repo" in
    libmusicforge|libsdrforge)
        cat >> "$work/Containerfile" <<'EOF'
RUN /opt/quality/bin/python -m pip install --no-cache-dir hatchling==1.27.0
RUN /opt/quality/bin/python -m pip check
RUN /opt/quality/bin/python -I -c "import hatchling.build"
EOF
        ;;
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
