# Development conventions

- Work on the established branch; obtain approval before creating another branch.
- Maintain one Linear task per branch unless an exception is explicitly agreed.
- Agents own implementation, formatting, commits and pushes. Keep validation checkouts read-only.
- Synchronize with `git fetch origin`, `git switch <existing-branch>` and `git pull --ff-only`.
- Use `ruff check`, `ruff format` and `python -m pytest`. Run `ruff format --check` in validation checkouts.
- Prefer hosted Ubuntu CI for unit tests; reserve hardware tests for local execution.
- Use SSH for Git transport and `gh` for GitHub administration. Keep read-only VPS deploy keys outside validation containers.
- Upgrade pip during network-enabled provisioning, never offline validation; leave Termux pip to its package manager.
- Watch dispatched workflows through completion and retrieve their diagnostics.
- Use `forge-clipboard` and `$TMPDIR` for diagnostic sharing; tolerate unavailable clipboards.
- Keep strict mypy rollout on its established development branch; do not expand patch-release scope.

## Python packaging standard

- Use setuptools with `setuptools.build_meta` and `setuptools>=77` in
  `pyproject.toml`. Do not introduce alternative build backends without approval.
- For libraries using a src layout, use setuptools package discovery scoped to
  the intended package. Preserve source distribution contents with MANIFEST.in.
- Validate wheel and source distribution contents and installation, including
  offline builds using the provisioned Forge CI environment.

## Deployment privacy

Never commit machine-specific mount identifiers, hostnames, IP addresses, personal filesystem paths, runner identifiers, or credentials. Use portable service paths and host-local configuration (including systemd drop-ins). Keep credentials separate. Audit tracked changes for private infrastructure details before committing.

- Keep consumer entry points in `scripts/`, packaged resources in
  `forge_ci_engine/`, contributor tooling in `development/` and host
  administration and service templates in `infrastructure/`.
- Use the existing repository registry schema for consumer authorization.
  Require explicit activation and validate every dispatch target before use.
- Read deployment identity, credentials and machine settings from trusted
  external configuration. Use fictional identities in examples and tests.
- Check workflow, service, script and package references whenever moving files.
  Keep preexisting release artifacts immutable and report sensitive history
  findings through a private channel.
