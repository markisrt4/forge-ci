#!/usr/bin/env bash
set -euo pipefail
mountpoint -q /srv/forge-ci
# Keep coordination inodes outside the service-owned storage tree.
root=/var/lib/forge-ci-locks
if [[ ! -e "$root" ]]; then
    mkdir -m 0755 "$root"
fi
[[ -d "$root" && ! -L "$root" && $(stat -c %u "$root") == 0 ]]
mode=$(stat -c %a "$root")
(( (8#$mode & 0022) == 0 ))
for name in storage workload; do
    path="$root/$name.lock"
    # Never replace an existing lock inode.
    if [[ ! -e "$path" ]]; then
        (umask 022; set -o noclobber; : > "$path") || exit 1
    fi
    [[ -f "$path" && ! -L "$path" ]]
    [[ $(stat -c %h "$path") == 1 ]]
    chown root:root "$path"
    chmod 0644 "$path"
done
