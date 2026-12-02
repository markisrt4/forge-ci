# forge-ci
Centralized quality automation for M.R. TechForge repositories


## Python consumer configuration

Install the validated wheel from the private package-release workflow using an
authorized GitHub account. Verify SHA256SUMS before installation. Pin the
artifact run and revision; do not install from a moving branch.

Create forge-ci.toml in the consumer repository:

```toml
schema_version = 1
language = "python"
doxygen_root = "src/example"

[environment]
termux_no_deps = true

[documentation]
doxygen_generate = true
doxygen_version = "1.15.0"
doxygen_config = "Doxyfile"
```

The environment and documentation tables are optional. On Termux, the
termux_no_deps policy installs the editable project without resolving
dependencies and runs pip check afterward. Install native and quality
dependencies separately before setup. This policy does not create or delete
virtual environments or install operating-system packages.

Activate the repository's existing quality environment, install the pinned
Forge CI wheel, then run:

```sh
forge-ci setup --extra quality
forge-ci check
forge-ci types
forge-ci test -- -k example
forge-ci docs
forge-ci docs-build
forge-ci validate
forge-ci build
```

Use forge-ci fix for explicit safe corrections. Validation is read-only with
respect to source files. Only run these commands on trusted checkouts; tests,
builds and dependency installation execute repository-controlled code.

The private release-candidate artifact is not a permanent package registry.
Consumer workflows must not expose private access credentials to untrusted
pull requests.

## Central validation and rollout

The Forge CI validation workflow (`.github/workflows/ruff-quality.yml`) runs
Ruff and static validators on the VPS, and strict mypy, unit tests and library
package builds on GitHub-hosted Ubuntu. Full validation requires the aggregate
gate to succeed. OpenRoadCode is an application and does not require a wheel.

Dispatch read-only validation with an exact current branch revision:

```sh
repo=OpenRoadCode
branch=master
revision=$(gh api "repos/markisrt4/$repo/commits/$branch" --jq .sha)
gh workflow run ruff-quality.yml -R markisrt4/forge-ci --ref main \
  -f repository="$repo" -f branch="$branch" -f expected_sha="$revision" \
  -f apply=false -f full_gate=true
gh run list -R markisrt4/forge-ci --workflow ruff-quality.yml --limit 5
# Watch the dispatch run ID returned by the list.
gh run watch RUN_ID -R markisrt4/forge-ci --exit-status
```

The library default branches are main. libWeatherForge supports read-only
validation and optional commit-status reporting. Default branches never receive
automatic corrections. Manual correction authorization is separate from
webhook activation. Do not authorize a deleted branch or a fork.

Before retiring consumer workflows, verify an active same-repository PR:
safe correction reproduction, exact patch digest, non-force push, all applicable
validation jobs, and the Forge CI / validation status on the final PR head.
The hosted reporting token needs commit-status write access; the VPS must
not receive it. Keep existing required checks until this verification succeeds.

Routine tests and builds belong on hosted Ubuntu, not developer devices.
Reserve local testing for hardware and targeted platform compatibility.


## Incremental validation

Use `forge-ci types -- path/to/package` for focused mypy checks. Targets
must exist inside the repository; forwarded options are not supported.
The configured policy and platform-specific mypy flags remain active.
Without targets, `forge-ci types` checks the configured default scope.
Focused checks do not replace `forge-ci validate`.

Use `forge-ci types-report` to count explicit TOML mypy file targets.
This is an entry-point inventory, not proof of strict typing coverage.
Imported modules and per-module overrides are not measured. Configurations
with competing INI files or discovery exclusions are rejected.

For multiple production directories, configure:

```toml
[quality]
module_roots = ["src", "controllers"]
max_module_lines = 500
module_exceptions = "forge-ci-exceptions.toml"
```

Roots must exist, be repository-relative and not overlap. With
`module_roots`, exception keys are repository-relative. Existing
`module_root` configurations retain source-root-relative exception keys.
Do not configure both root options.

## Local synchronization and workflow reports

From a trusted checkout with the quality environment activated, run
`forge-ci validate --sync` to fetch and fast-forward the existing branch
before validation. The command refuses dirty checkouts, missing remote
branches, divergent history and revision mismatches. It never automatically
stashes or resets changes. Ordinary `forge-ci validate` remains suitable for
uncommitted work. Forge CI itself includes a configuration for its existing
lint, format, strict typing, unit test and package build checks.

Dispatch and monitor a read-only central validation run:

```sh
forge-ci report --dispatch OpenRoadCode --branch feature/native-adsb-map --clipboard
```

The dispatch resolves the exact remote revision and monitors the returned run
ID. Retrieve an existing run with `forge-ci report --run RUN_ID --clipboard`,
or use `forge-ci watch-ci RUN_ID --target-repo markisrt4/forge-ci`.
The `ci-logs` command uses the same concise reporting path. Reports preserve
failed-step context and deduplicate repeated diagnostics across jobs.

Set `FORGE_CLIPBOARD_DISABLED=1` to suppress clipboard delivery. Nested pytest
processes are also prevented from writing to the real clipboard. Local
validation accumulates stage output and copies failure diagnostics only after
completion. Clipboard transport success does not guarantee delivery on every
platform; retain the diagnostic log when delivery cannot be verified.

### Standalone VPS clipboard launcher

From a trusted Forge CI checkout with an existing quality environment, run
`bash scripts/install_clipboard_wrapper.sh`. This installs Forge CI in editable
mode and atomically replaces the user-local launcher in `~/.local/bin`.
Keep that directory on PATH. No virtual environment activation is required
for the launcher. Restart the Termux listener after updating its source.

`forge-clipboard --probe` reports relay connectivity and advertised readback
support without changing the clipboard. Advertised support is not proof of
Android clipboard access. Use `forge-clipboard --full --verify FILE` to compare
actual readback bytes. Verification failure may occur after a successful write.
The relay accepts at most 1 MiB per request.
