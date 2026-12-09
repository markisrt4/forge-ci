#!/usr/bin/env bash
# Dispatch and watch the full quality gate for each enrolled consumer revision.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
owner=${FORGE_CI_OWNER:?Set the consumer repository owner}
targets=$(python3 -I "$root/forge_ci/registry.py" "${FORGE_CI_REGISTRY:-$root/repositories.toml}" "$owner")
[[ -n "$targets" ]] || exit 0
failed=0
while IFS=$'\t' read -r repo branch _; do
    encoded=$(jq -rn --arg branch "$branch" '$branch|@uri')
    sha=$(gh api "repos/$owner/$repo/commits/$encoded" --jq .sha)
    [[ "$sha" =~ ^[0-9a-f]{40}$ ]]
    request="release-$GITHUB_RUN_ID-$repo-$sha"
    find_run() {
        gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle,status,conclusion \
            --jq "[.[] | select((.displayTitle | endswith(\"$request\")) and (.status != \"completed\" or .conclusion == \"success\"))] | first | .databaseId // empty"
    }
    id=$(find_run)
    if [[ -z "$id" ]]; then
        previous=$(gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle \
            --jq "[.[] | select(.displayTitle | endswith(\"$request\")) | .databaseId] | max // 0")
        [[ "$previous" =~ ^[0-9]+$ ]]
        gh workflow run ruff-quality.yml --ref main \
            -f repository="$repo" -f branch="$branch" -f expected_sha="$sha" \
            -f request_id="$request" -f apply=false -f full_gate=true -f report_status=true
        for attempt in {1..40}; do
            id=$(gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle \
                --jq "[.[] | select((.displayTitle | endswith(\"$request\")) and .databaseId > $previous)] | first | .databaseId // empty")
            [[ -z "$id" ]] || break
            sleep 3
        done
    fi
    if [[ "$id" =~ ^[0-9]+$ ]] && gh run watch "$id" --exit-status; then
        printf '%s: validation %s passed\n' "$repo" "$id" >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
    else
        printf '%s: validation failed or run unavailable\n' "$repo" >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
        failed=1
    fi
done <<< "$targets"
exit "$failed"
