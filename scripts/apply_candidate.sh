#!/usr/bin/env bash
set -euo pipefail
source_dir=$1
expected=${2:-}
repository=${3:-${TARGET_REPO:-}}
engine_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[[ -z "$expected" || "$expected" =~ ^[0-9a-f]{64}$ ]]
cd "$source_dir"
test "$(ruff --version)" = 'ruff 0.17.6'
case "$repository" in
    libSDRForge) docs_root=src/sdrforge ;;
    libMusicForge) docs_root=src/musicforge ;;
    *) docs_root= ;;
esac
if [[ -n "$docs_root" ]]; then
    test -d "$docs_root"
    test -z "$(find "$docs_root" -type l -print -quit)"
    test "$(realpath "$docs_root")" = "$PWD/$docs_root"
    python3 -I -B "$engine_dir/../forge_ci_engine/check_docstrings.py" --root "$docs_root" --fix
fi
ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --fix --no-fix-only --no-unsafe-fixes .
ruff format --line-length 100 .
actual=$(git diff --binary --no-ext-diff --no-textconv | sha256sum | cut -d ' ' -f1)
if [[ -n "$expected" ]]; then
    test "$actual" = "$expected"
fi
ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --no-fix --no-fix-only .
ruff format --line-length 100 --check .
