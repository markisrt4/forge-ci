#!/usr/bin/env bash
# Shared specialized checks, using an already provisioned environment.
set -euo pipefail
repo=$1
case "$repo" in
    libNetworkForge) exit 0 ;;
    libSDRForge|libMusicForge|OpenRoadCode) ;;
    *) exit 2 ;;
esac
test "$(doxygen --version | cut -d' ' -f1)" = 1.15.0 || exit 2
if [[ "$repo" == OpenRoadCode ]]; then
    python -m pytest ci/unit_test/test_docs_inventory.py
    python ci/docs_inventory.py --check
fi
isolated=$(mktemp -d)
trap 'rm -rf -- "$isolated"' EXIT
git ls-files -z | tar --null -T - -cf - | tar -xf - -C "$isolated"
(
    cd "$isolated"
    mkdir -p build/doxygen
    doxygen Doxyfile
    if [[ "$repo" == OpenRoadCode && -s build/doxygen-warnings.log ]]; then
        cat build/doxygen-warnings.log >&2
        exit 1
    fi
)
if [[ "$repo" != OpenRoadCode ]]; then
    exit 0
fi
python ci/check_ui_boundaries.py
python -I -c 'from forge_ci.cli import main; raise SystemExit(main())' --suite integration test
ORC_LOG_DIR="$isolated/logging" python -m pytest -q common/logging/unit_test
cmake -S apps/map_renderer/component_test -B build/logging -DPython3_EXECUTABLE="$(command -v python)"
cmake --build build/logging --parallel 1
ctest --test-dir build/logging --output-on-failure
node --test frontends/web/audio_analysis/unit_test/*.js
for script in development/termux/build_navigation_stack.sh scripts/runit/install_termux_services.sh scripts/runit/openroadcode-adsb/run scripts/systemd/install_service_manager_systemd.sh development/debian/install_streaming_radio.sh development/termux/install_streaming_radio.sh development/docs/docs-preview.sh; do
    bash -n "$script"
done
test -z "$(find scripts/runit -type d -name supervise -print -quit)"
git diff --check
