#!/usr/bin/env bash
set -euo pipefail
source_dir=$1
expected=$2
[[ "$expected" =~ ^[0-9a-f]{64}$ ]]
cd "$source_dir"
test "$(ruff --version)" = 'ruff 0.17.6'
ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --fix --no-fix-only --no-unsafe-fixes .
ruff format --line-length 100 .
actual=$(git diff --binary --no-ext-diff --no-textconv | sha256sum | cut -d ' ' -f1)
test "$actual" = "$expected"
ruff check --extend-select E4,E7,E9,F,B,I --line-length 100 --no-fix --no-fix-only .
ruff format --line-length 100 --check .
