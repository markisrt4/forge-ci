#!/usr/bin/env bash
# Configure the release transport in a GitHub-hosted job.
set -euo pipefail
: "${FORGE_RELEASE_SSH_KEY:?Configure the release SSH identity}"
: "${FORGE_RELEASE_SSH_KNOWN_HOSTS:?Configure trusted GitHub SSH host keys}"
: "${RUNNER_TEMP:?Missing runner temporary directory}"
: "${GITHUB_ENV:?Missing workflow environment file}"
umask 077
directory=$(mktemp -d "$RUNNER_TEMP/forge-release-ssh.XXXXXXXX")
printf '%s\n' "$FORGE_RELEASE_SSH_KEY" > "$directory/key"
printf '%s\n' "$FORGE_RELEASE_SSH_KNOWN_HOSTS" > "$directory/known_hosts"
printf -v GIT_SSH_COMMAND 'ssh -o BatchMode=yes -o IdentitiesOnly=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=%q -i %q' "$directory/known_hosts" "$directory/key"
export GIT_SSH_COMMAND
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd -P)
targets=$(python3 -I "$root/forge_ci/registry.py" "${FORGE_CI_REGISTRY:-$root/repositories.toml}" "$GITHUB_REPOSITORY_OWNER")
git ls-remote --exit-code "git@github.com:$GITHUB_REPOSITORY.git" HEAD >/dev/null
if [[ -n "$targets" ]]; then
    while IFS=$'\t' read -r repo branch _; do
        git ls-remote --exit-code "git@github.com:$GITHUB_REPOSITORY_OWNER/$repo.git" "refs/heads/$branch" >/dev/null
    done <<< "$targets"
fi
printf 'GIT_SSH_COMMAND=%s\n' "$GIT_SSH_COMMAND" >> "$GITHUB_ENV"
