#!/usr/bin/env bash
# Dispatch and watch the full quality gate for each enrolled consumer revision.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
owner=${FORGE_CI_OWNER:?Set the consumer repository owner}
targets=$(python3 -I "$root/forge_ci/registry.py" "${FORGE_CI_REGISTRY:-$root/repositories.toml}" "$owner")
[[ -n "$targets" ]] || exit 0
failed=0
correlation=${FORGE_CI_CERTIFICATION_RUN_ID:-${GITHUB_RUN_ID:?Set a certification run ID}}
[[ "$correlation" =~ ^[0-9]+$ ]]
retry_read() {
    local attempt
    for attempt in 1 2 3 4 5; do
        if "$@"; then
            return 0
        fi
        if (( attempt < 5 )); then
            sleep "$((attempt * 2))"
        fi
    done
    return 1
}
while IFS=$'\t' read -r repo branch _; do
    encoded=$(jq -rn --arg branch "$branch" '$branch|@uri')
    sha=$(retry_read gh api "repos/$owner/$repo/commits/$encoded" --jq .sha)
    [[ "$sha" =~ ^[0-9a-f]{40}$ ]]
    request="release-$correlation-$repo-$sha"
    find_run() {
        retry_read gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle,status,conclusion \
            --jq "[.[] | select((.displayTitle | endswith(\"$request\")) and (.status != \"completed\" or .conclusion == \"success\"))] | first | .databaseId // empty"
    }
    id=$(find_run)
    if [[ -z "$id" ]]; then
        previous=$(retry_read gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle \
            --jq "[.[] | select(.displayTitle | endswith(\"$request\")) | .databaseId] | max // 0")
        [[ "$previous" =~ ^[0-9]+$ ]]
        gh workflow run ruff-quality.yml --ref main \
            -f repository="$repo" -f branch="$branch" -f expected_sha="$sha" \
            -f request_id="$request" -f apply=false -f full_gate=true -f report_status=true
        for attempt in {1..40}; do
            id=$(retry_read gh run list --workflow ruff-quality.yml --limit 100 --json databaseId,displayTitle \
                --jq "[.[] | select((.displayTitle | endswith(\"$request\")) and .databaseId > $previous)] | first | .databaseId // empty")
            [[ -z "$id" ]] || break
            sleep 3
        done
    fi
    outcome=unavailable
    if [[ "$id" =~ ^[0-9]+$ ]]; then
        for poll in {1..180}; do
            if state=$(retry_read gh run view "$id" --json status,conclusion --jq '[.status,.conclusion] | join(":")'); then
                if [[ "$state" == completed:* ]]; then
                    outcome=${state#completed:}
                    break
                fi
            fi
            sleep 10
        done
    fi
    if [[ "$outcome" == success ]]; then
        printf '%s: validation %s passed\n' "$repo" "$id" >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
    else
        printf '%s: validation %s outcome=%s\n' "$repo" "${id:-unknown}" "$outcome" >> "${GITHUB_STEP_SUMMARY:-/dev/stdout}"
        failed=1
    fi
done <<< "$targets"
exit "$failed"
