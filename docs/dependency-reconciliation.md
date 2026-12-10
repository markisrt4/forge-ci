# Dependency reconciliation

Forge CI separates explicit provisioning from read-only quality validation.
A matching Git revision does not establish that its runtime requirements are
installed. Synchronization submits declared roots together to pip, retaining
exact source declarations, and verifies installed provenance and dependency
health afterward.

From the consumer repository, using the intended quality interpreter:

```sh
python -m forge_ci dependencies sync --environment quality --dry-run --json
python -m forge_ci dependencies sync --environment quality --json
python -m forge_ci dependencies check
python -m forge_ci.dependencies
```

The first command previews resolution without installing packages. Resolver
metadata preparation may still require network access and temporary files.
JSON output summarizes root status and health; diagnostics go to stderr.
Missing optional roots are excluded unless explicitly selected. Protected
local or editable roots can block synchronization; use a separate clean
environment rather than modifying a development checkout.

Quality tool provisioning invokes synchronization before its final health
check. Validation itself does not repair dependencies. A resolver failure
must stop provisioning. Pip installation is not an atomic transaction;
after an interrupted installation, reconcile again or recreate the environment.

## Acceptance

Use a disposable quality environment. Install a pinned library without its
runtime dependencies, confirm revision verification succeeds and dependency
health fails, then run synchronization. Confirm both checks pass and the
original Git revision is retained. Repeat synchronization and check that no
unnecessary package changes occur. Repeat with conflicting requirements,
optional roots and protected editable installations. On Termux verify native
packages remain compatible and the existing native health exceptions remain
narrowly enforced. Do not use a production runtime for destructive tests.
