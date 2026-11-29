#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
set -euo pipefail

if [[ $# -ne 2 || ! "$1" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Usage: bash bootstrap_quality.sh VERSION REPOSITORY_DIRECTORY" >&2
    exit 2
fi
version="$1"
cd "$2"
test -f forge-ci.toml
test -f pyproject.toml
unset PYTHONPATH PYTHONHOME
export PYTHONNOUSERSITE=1

artifact_dir="$(mktemp -d)"
trap 'rm -rf "$artifact_dir"' EXIT
gh release download "v$version" --repo markisrt4/forge-ci \
    --pattern "forge_ci-$version-*.whl" --pattern SHA256SUMS --dir "$artifact_dir"
(
    cd "$artifact_dir"
    grep -E "^[0-9a-f]{64}  forge_ci-${version//./[.]}-.*[.]whl$" SHA256SUMS | sha256sum -c -
)
shopt -s nullglob
wheels=("$artifact_dir"/forge_ci-"$version"-*.whl)
test "${#wheels[@]}" -eq 1

if [[ -L .venv-quality ]]; then
    echo "Quality environment must not be a symlink" >&2
    exit 1
fi
if [[ ! -e .venv-quality ]]; then
    python -m venv .venv-quality
fi
test -f .venv-quality/pyvenv.cfg
test -x .venv-quality/bin/python
.venv-quality/bin/python -m pip install --no-deps --force-reinstall "${wheels[0]}"
.venv-quality/bin/python -I -c \
    'from importlib.metadata import version; import sys; sys.exit(version("forge-ci") != sys.argv[1])' \
    "$version"
export PATH="$PWD/.venv-quality/bin:$PATH"
.venv-quality/bin/python -I -c 'from forge_ci.cli import main; raise SystemExit(main())' setup-tools
