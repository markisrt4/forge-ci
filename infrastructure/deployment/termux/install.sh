#!/usr/bin/env bash
# Install supervised clipboard services on Termux.
set -euo pipefail
: "${PREFIX:?Run this installer locally in Termux}"
: "${HOME:?}"
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/../../.." && pwd)
cli="$root/.venv-quality/bin/forge-clipboard"
[[ -x "$cli" ]] || { echo "Install Forge CI in .venv-quality first." >&2; exit 1; }
"$cli" --help | grep -q -- '--listen' || exit 1
command -v sv-enable >/dev/null || { echo "Install termux-services first." >&2; exit 1; }
command -v ssh >/dev/null
config="$HOME/.config/forge-ci"
state="$HOME/.local/state/forge-ci"
umask 077
mkdir -p "$config" "$state" "$HOME/.local/bin"
chmod 700 "$config" "$state"
if [[ ! -e "$config/termux.env" ]]; then
    printf 'FORGE_SSH_HOST=%q\nFORGE_REMOTE_SOCKET=%q\nFORGE_CLIPBOARD_CLI=%q\n' \
        "${FORGE_SSH_HOST:-vps}" "${FORGE_REMOTE_SOCKET:-.forge-clipboard-termux.sock}" "$cli" > "$config/termux.env"
fi
for service in forge-clipboard forge-clipboard-tunnel; do
    target="$PREFIX/var/service/$service"
    mkdir -p "$target"
    # Do not interrupt an existing service during installation.
    { printf '#!%s/bin/bash\n' "$PREFIX"; cat "$root/deployment/termux/$service/run"; } > "$target/run"
    chmod 700 "$target/run"
done
{ printf '#!%s/bin/bash\n' "$PREFIX"; cat "$root/deployment/termux/forge-vps"; } > "$HOME/.local/bin/forge-vps"
chmod 700 "$HOME/.local/bin/forge-vps"
for service in forge-clipboard forge-clipboard-tunnel; do
    sv-enable "$service"
done
echo 'Open a new Termux session if the service supervisor is not running.'
echo 'Connect using ~/.local/bin/forge-vps (or add ~/.local/bin to PATH).'
