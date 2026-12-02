# VPS clipboard login setup

As the ordinary VPS login user, from the Forge CI checkout, run:

```bash
bash infrastructure/setup_vps_clipboard.sh
source ~/.bashrc
forge-clipboard --probe
```

The installer requires an existing .venv-quality installation and creates a
per-user wrapper in ~/.local/bin. No virtual environment activation is needed
for clipboard commands. Other quality tools still require their normal environment.
The wrapper honors an explicit FORGE_CLIPBOARD_SOCKET and otherwise selects an
existing Termux socket before the Ubuntu socket in SSH sessions. Socket existence
does not guarantee relay health; use --probe. Existing login configuration is
preserved. The Termux listener and SSH tunnel must already be running.

Reconnect after installation and verify with:

```bash
echo "Automatic clipboard login works!" | forge-clipboard
```

The checkout path is resolved locally at installation, not stored in the repository.
Re-run the installer if the checkout moves. Remove the managed wrapper and the
marked PATH block to uninstall. Existing legacy socket selection in .bashrc can
remain, but explicit socket selection takes precedence over wrapper discovery.
