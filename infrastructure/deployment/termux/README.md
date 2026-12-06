# Termux clipboard deployment

Install Termux:API (matching the Termux app distribution), then run locally:

```bash
pkg install termux-services openssh termux-api
cd ~/src/forge-ci
source .venv-quality/bin/activate
python -m pip install --no-deps -e .
bash infrastructure/deployment/termux/install.sh
```

Open a new Termux session to start the service supervisor. Stop any manually
started clipboard listener and reverse tunnel before switching to these services.
If migrating an existing installation, restart both services after installation.

```bash
sv restart forge-clipboard
sv restart forge-clipboard-tunnel
sv status forge-clipboard
sv status forge-clipboard-tunnel
~/.local/bin/forge-vps
```

The VPS requires Forge CI with relay support and an SSH server allowing Unix
socket forwarding. Verify with `forge-clipboard --probe` on the VPS.

Host-local configuration is stored in ~/.config/forge-ci/termux.env and preserved
on reinstall. Set FORGE_SSH_HOST to your SSH alias and FORGE_REMOTE_SOCKET to a
home-relative socket filename (default .forge-clipboard-termux.sock). SSH must
support noninteractive authentication and must not already forward that socket
in the host alias. The remote checkout is assumed to be ~/src/forge-ci.

Termux Services starts the services when Termux starts, not necessarily on device
boot. Android battery restrictions can interrupt background processes. A stale
socket after a forced process termination may require manual removal after
confirming no listener is active. Never remove a live socket.
