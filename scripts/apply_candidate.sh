#!/usr/bin/env bash
set -euo pipefail
source_dir=$1
expected=${2:-}
repository=${3:-${TARGET_REPO:-}}
engine_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
[[ -z "$expected" || "$expected" =~ ^[0-9a-f]{64}$ ]]
quality_python=${FORGE_CI_PYTHON:-python3}
ruff=$("$quality_python" -I -B - "$engine_dir/../forge_ci/environment.py" <<'PYTHON'
from runpy import run_path
import sys

print(run_path(sys.argv[1])["ruff_executable"]())
PYTHON
)
cd "$source_dir"
actual_version=$("$ruff" --version)
if [[ "$actual_version" != 'ruff 0.17.6' ]]; then
    printf 'Expected Ruff 0.17.6 at %s, got %s. Run forge-ci sync-tools.\n' "$ruff" "$actual_version" >&2
    exit 1
fi
case "$repository" in
    libSDRForge) docs_root=src/sdrforge ;;
    libMusicForge) docs_root=src/musicforge ;;
    *) docs_root= ;;
esac
if [[ -n "$docs_root" ]]; then
    test -d "$docs_root"
    test -z "$(find "$docs_root" -type l -print -quit)"
    test "$(realpath "$docs_root")" = "$PWD/$docs_root"
    "$quality_python" -I -B "$engine_dir/../forge_ci_engine/check_docstrings.py" --root "$docs_root" --fix
fi
"$ruff" check --extend-select E4,E7,E9,F,B,I --line-length 100 --fix --no-fix-only --no-unsafe-fixes .
"$ruff" format --line-length 100 .
actual=$(git diff --binary --no-ext-diff --no-textconv | sha256sum | cut -d ' ' -f1)
if [[ -n "$expected" ]]; then
    test "$actual" = "$expected"
fi
"$ruff" check --extend-select E4,E7,E9,F,B,I --line-length 100 --no-fix --no-fix-only .
"$ruff" format --line-length 100 --check .
