#!/usr/bin/env bash
set -euo pipefail
mountpoint -q /srv/forge-ci
# The mount root must not be writable by the service account.
[[ $(stat -c %u /srv/forge-ci) == 0 ]]
mode=$(stat -c %a /srv/forge-ci)
(( (8#$mode & 0022) == 0 ))
for name in storage workload; do
    path="/srv/forge-ci/$name.lock"
    # Never replace an existing lock inode.
    if [[ ! -e "$path" ]]; then
        (umask 022; set -o noclobber; : > "$path") || exit 1
    fi
    [[ -f "$path" && ! -L "$path" ]]
    [[ $(stat -c %h "$path") == 1 ]]
    chown root:root "$path"
    chmod 0644 "$path"
done
