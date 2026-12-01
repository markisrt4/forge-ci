#!/usr/bin/env bash
set -euo pipefail
repo=$1
expected_version=${2:?Missing Python version}
export PATH=/opt/quality/bin:/usr/local/bin:/usr/bin:/bin
export HOME=/tmp
export XDG_CACHE_HOME=/tmp/cache
export XDG_STATE_HOME=/tmp/state
export PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME
# Only documented diagnostic exit codes are classified as quality failures.
gate() {
    local label=$1 status=0
    shift
    echo "=== $label ==="
    "$@" || status=$?
    case "$status" in
        0) echo "PASS: $label" ;;
        1) echo "FAIL: $label"; exit 1 ;;
        *) echo "ERROR: $label (exit $status)"; exit 2 ;;
    esac
}
test -x /opt/quality/bin/ruff || exit 2
test -x /opt/quality/bin/python || exit 2
python -I -c 'import sys; assert ".".join(map(str, sys.version_info[:2])) == sys.argv[1]' "$expected_version" || exit 2
python --version || exit 2
ruff --version || exit 2
python -I -c 'import importlib.metadata as m; assert m.version("mypy") == "2.4.1"' || exit 2
if [[ "$repo" == forge-ci ]]; then
    # Install the exact candidate offline into writable, isolated temporary storage.
    candidate=$(mktemp -d "${TMPDIR:-/tmp}/forge-candidate.XXXXXXXX") || exit 2
    export PIP_DISABLE_PIP_VERSION_CHECK=1
    command -v jq >/dev/null || { echo "Missing jq" >&2; exit 2; }
    python -m venv "$candidate" || exit 2
    python -I -c 'import shutil, sys, sysconfig; shutil.copytree(sysconfig.get_path("purelib"), sys.argv[1], dirs_exist_ok=True)' "$candidate/lib/python$expected_version/site-packages" || exit 2
    export PATH="$candidate/bin:$PATH"
    PIP_NO_INDEX=1 python -m pip install --no-build-isolation --no-deps . || exit 2
    (cd "$candidate" && forge-ci --help) || exit 2
    targets=(forge_ci tests scripts)
    gate "Ruff lint" ruff check --no-fix --no-fix-only "${targets[@]}"
    gate "Ruff formatting" ruff format --check "${targets[@]}"
    gate "Strict mypy" python -m mypy --strict --cache-dir=/dev/null forge_ci scripts/check_docstrings.py scripts/check_markdown_links.py scripts/check_mermaid_legends.py
    gate "Unit tests" python -m pytest tests
    (cd "$candidate" && gate "Installed CLI help" forge-ci --help)
    exit 0
fi
# Install the deployed candidate, never the image's historical Forge CI release.
candidate=$(mktemp -d "${TMPDIR:-/tmp}/forge-consumer.XXXXXXXX") || exit 2
trap 'rm -rf -- "$candidate"' EXIT
mkdir "$candidate/engine"
cp -R /engine/forge_ci /engine/scripts /engine/pyproject.toml "$candidate/engine/"
echo "Candidate engine revision: $(cat /engine/REVISION)"
# Retain the image's dependency environment and executable paths; overlay only
# the candidate package in an isolated virtual environment.
python -m venv "$candidate/venv" || exit 2
python -I -c 'import shutil, sys, sysconfig; shutil.copytree(sysconfig.get_path("purelib"), sys.argv[1], dirs_exist_ok=True)' "$candidate/venv/lib/python$expected_version/site-packages" || exit 2
export PATH="$candidate/venv/bin:$PATH"
PIP_NO_INDEX=1 python -m pip install --no-build-isolation --no-deps --force-reinstall "$candidate/engine" || exit 2
python -I -c 'from pathlib import Path; import forge_ci.cli, sys; assert Path(forge_ci.cli.__file__).resolve().is_relative_to(Path(sys.prefix).resolve())' || exit 2
gate "Candidate tool preflight" python -I -m forge_ci.verify_tools
gate "Static validation" bash /engine/scripts/static_gate.sh "$repo"
gate "Ruff lint" ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --no-fix --no-fix-only .
gate "Ruff formatting" ruff format --line-length 100 --check .
gate "Strict mypy" python -I -m mypy --strict --cache-dir=/dev/null
# Preserve repository-specific suite discovery; CLI errors remain conservative.
python -I -c 'from forge_ci.cli import main; raise SystemExit(main())' test -- -q || exit 2
case "$repo" in
    OpenRoadCode) ;;
    *) PIP_NO_INDEX=1 python -I -m build --no-isolation || exit 2 ;;
esac
if [[ "$repo" == OpenRoadCode || "$expected_version" == 3.13 ]]; then
    bash /engine/scripts/specialized_gate.sh "$repo" || exit 2
fi
if [[ "$repo" == OpenRoadCode ]]; then
    xvfb-run -a python -m pytest -q -rs frontends/tk/games/unit_test/test_games_panel_layout.py || exit 2
fi

# Consumer certification remains disabled until candidate-engine parity is verified.
echo "Consumer certification unavailable: candidate engine parity is not established." >&2
exit 2
