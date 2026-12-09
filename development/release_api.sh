#!/usr/bin/env bash
# Bound individual GitHub reads so transient API failures cannot block rollout indefinitely.
retry_gh_read() {
    local attempt
    for attempt in 1 2 3 4; do
        if timeout 20s gh "$@"; then
            return 0
        fi
        if (( attempt < 4 )); then
            sleep "$((2 ** (attempt - 1)))"
        fi
    done
    return 1
}
