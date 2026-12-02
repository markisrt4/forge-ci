#!/usr/bin/env bash
# Synchronize only registered release pins after distribution verification.
set -euo pipefail
: "${FORGE_CI_OWNER:?Set the consumer repository owner}"
[[ "$FORGE_CI_OWNER" =~ ^[A-Za-z0-9-]+$ ]]
version=$1
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
gh auth setup-git
for repo in forge-ci OpenRoadCode libSDRForge libNetworkForge libMusicForge; do
    branch=main
    [[ "$repo" != OpenRoadCode ]] || branch=master
    full="$FORGE_CI_OWNER/$repo"
    test "$(gh api "repos/$full" --jq .default_branch)" = "$branch"
    git clone --quiet --depth 1 --branch "$branch" "https://github.com/$full.git" "$work/$repo"
    (
        cd "$work/$repo"
        original=$(git rev-parse HEAD)
        python3 -I - "$repo" "$version" <<'PY'
import re
import sys
from pathlib import Path

repo, version = sys.argv[1:]
registry = {
    "forge-ci": [
        (".github/actions/provision-quality/action.yml", r"(?<=version=)\d+\.\d+\.\d+"),
        (".github/actions/provision-quality/action.yml", r'(?<= == ")\d+\.\d+\.\d+'),
    ],
    "OpenRoadCode": [
        ("scripts/install_forge_ci.sh", r"(?<=version=)\d+\.\d+\.\d+"),
        ("ci/quality_gate.py", r'(?<=installed != ")\d+\.\d+\.\d+'),
        ("ci/unit_test/test_quality_gate.py", r'(?<=commands = \[\]\n    monkeypatch.setattr\(quality_gate, "version", lambda name: ")\d+\.\d+\.\d+'),
    ],
}
for library in ("libSDRForge", "libNetworkForge", "libMusicForge"):
    registry[library] = [
        ("scripts/install_forge_ci.sh", r"(?<=version=)\d+\.\d+\.\d+"),
    ]
entries = registry[repo]
for name, pattern in entries:
    path = Path(name)
    if path.resolve() != Path.cwd() / path or not path.is_file():
        raise SystemExit(f"Invalid pin path: {path}")
    source = path.read_text()
    matches = re.findall(pattern, source)
    if len(matches) != 1:
        raise SystemExit(f"Unexpected pin count: {path}")
    if tuple(map(int, matches[0].split("."))) > tuple(map(int, version.split("."))):
        raise SystemExit(f"Refusing downgrade: {path}")
    updated = re.sub(pattern, version, source)
    if updated != source:
        path.write_text(updated)
PY
        if git diff --quiet; then
            echo "$repo: already synchronized"
        else
            git add -u
            git -c user.name=forge-ci -c user.email=forge-ci@users.noreply.github.com -c core.hooksPath=/dev/null commit -m "chore: synchronize Forge CI $version"
            test "$(gh api "repos/$full/commits/$branch" --jq .sha)" = "$original"
            git -c core.hooksPath=/dev/null push origin "HEAD:refs/heads/$branch"
        fi
        printf '%s: %s (%s)\n' "$repo" "$version" "$(git rev-parse HEAD)" >> "$GITHUB_STEP_SUMMARY"
    )
done
