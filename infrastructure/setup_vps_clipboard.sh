#!/usr/bin/env bash
# Install per-user clipboard access without activating the quality environment.
set -euo pipefail
root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
[[ $EUID != 0 ]] || { echo "Run as your login user, not root" >&2; exit 1; }
[[ -x "$root/.venv-quality/bin/forge-clipboard" ]] || {
    echo "Install Forge CI in .venv-quality first" >&2; exit 1;
}
mkdir -p "$HOME/.local/bin" "$HOME/.config/forge-ci"
wrapper="$HOME/.local/bin/forge-clipboard"
if [[ -e "$wrapper" ]] && ! grep -Fxq '# Managed by Forge CI VPS clipboard setup' "$wrapper"; then
    echo "Refusing to overwrite existing $wrapper" >&2
    exit 1
fi
[[ ! -L "$wrapper" ]] || exit 1
{
    printf '%s\n' '#!/usr/bin/env bash' '# Managed by Forge CI VPS clipboard setup'
    printf 'exec_path=%q\n' "$root/.venv-quality/bin/forge-clipboard"
    cat <<'EOF'
if [[ -z "${FORGE_CLIPBOARD_SOCKET:-}" && -n "${SSH_CONNECTION:-}" ]]; then
    for socket in "$HOME/.forge-clipboard-termux.sock" "$HOME/.forge-clipboard.sock"; do
        if [[ -S "$socket" ]]; then
            export FORGE_CLIPBOARD_SOCKET="$socket"
            break
        fi
    done
fi
exec "$exec_path" "$@"
EOF
} > "$wrapper"
chmod 0755 "$wrapper"
if ! grep -Fq '# Forge CI clipboard command path' "$HOME/.bashrc" 2>/dev/null; then
    cat >> "$HOME/.bashrc" <<'EOF'

# Forge CI clipboard command path
case ":$PATH:" in
    *":$HOME/.local/bin:"*) ;;
    *) export PATH="$HOME/.local/bin:$PATH" ;;
esac
EOF
fi
echo 'Installed clipboard wrapper. Source ~/.bashrc or reconnect.'
echo 'Run forge-clipboard --probe to verify the relay.'
