# Development conventions

- Work on the established branch; obtain approval before creating another branch.
- Maintain one Linear task per branch unless an exception is explicitly agreed.
- Agents own implementation, formatting, commits and pushes. Keep validation checkouts read-only.
- Synchronize with `git fetch origin`, `git switch <existing-branch>` and `git pull --ff-only`.
- Use `ruff check`, `ruff format` and `python -m pytest`. Run `ruff format --check` in validation checkouts.
- Prefer hosted Ubuntu CI for unit tests; reserve hardware tests for local execution.
- Watch dispatched workflows through completion and retrieve their diagnostics.
- Use `forge-clipboard` and `$TMPDIR` for diagnostic sharing; tolerate unavailable clipboards.
- Keep strict mypy rollout on its established development branch; do not expand patch-release scope.
