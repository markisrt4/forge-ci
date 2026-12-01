#!/usr/bin/env bash
set -euo pipefail
repo=$1
export PATH=/opt/quality/bin:/usr/local/bin:/usr/bin:/bin
export HOME=/tmp
export XDG_CACHE_HOME=/tmp/cache
export XDG_STATE_HOME=/tmp/state
export PYTHONNOUSERSITE=1
unset PYTHONPATH PYTHONHOME
test -x /opt/quality/bin/ruff
test -x /opt/quality/bin/python
bash /engine/scripts/static_gate.sh "$repo" || exit 2
python --version
ruff --version
ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --no-fix --no-fix-only .
ruff format --line-length 100 --check .
python -I -c 'import importlib.metadata as m; assert m.version("mypy") == "2.4.1"'
python -I -m mypy --strict --cache-dir=/dev/null
python -I -c 'from forge_ci.cli import main; raise SystemExit(main())' test -- -q
case "$repo" in
    OpenRoadCode) ;;
    *) PIP_NO_INDEX=1 python -I -m build --no-isolation ;;
esac
bash /engine/scripts/specialized_gate.sh "$repo" || exit 2
if [[ "$repo" == OpenRoadCode ]]; then
    xvfb-run -a python -m pytest -q -rs frontends/tk/games/unit_test/test_games_panel_layout.py
fi
