#!/usr/bin/env bash
# Shared static validation entry point; run from the target repository.
set -euo pipefail
engine=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
exec python3 -I -B -c 'import sys; sys.path.insert(0, sys.argv.pop(1)); from forge_ci.hosted_static import main; raise SystemExit(main())' "$engine" "$1"
