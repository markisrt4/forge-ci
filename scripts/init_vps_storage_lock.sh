#!/usr/bin/env bash
set -euo pipefail
mountpoint -q /srv/forge-ci
path=/srv/forge-ci/storage.lock
# Never replace an existing lock inode.
if [[ ! -e "$path" ]]; then
    (umask 022; set -o noclobber; : > "$path") || exit 1
fi
[[ -f "$path" && ! -L "$path" ]]
chown root:root "$path"
chmod 0644 "$path"
