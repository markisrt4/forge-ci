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

The three library default branches are main. Default branches never receive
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


## Native C and C++ validation (0.10.0)

Install CMake 3.24 or newer, a C/C++ compiler, clang-format, clang-tidy,
and CTest. Install Doxygen and Graphviz when native documentation is enabled.
The hosted native workflow provisions these tools on Ubuntu.

For a CMake-based C++ repository, configure:

```toml
schema_version = 1
language = "cpp"

[native]
source_roots = ["src", "include", "tests"]

[native.build]
directory = "build/forge-ci"
configuration = "Debug"
compiler = "gcc"
jobs = 2
warnings_as_errors = true

[native.matrix]
compilers = ["gcc", "clang"]
configurations = ["Debug", "Release"]
sanitizers = ["none", "undefined"]

[native.documentation]
config = "Doxyfile"
```

Use existing source directories and a repository-local .clang-format file.
The matrix and documentation tables are optional. Use language = "c" for C,
or language = "mixed" to combine native and Python validation in one repository.
Mixed projects retain their Python configuration alongside the native table.
Centralized mixed provisioning currently supports the standard library setup;
applications requiring custom dependency provisioning need separate integration.

```sh
forge-ci doctor
forge-ci check
forge-ci build
forge-ci types
forge-ci test
forge-ci docs
forge-ci validate
```

Native types runs clang-tidy using the compilation database. Native test runs
CTest and rejects an empty test suite. Native format and fix explicitly modify
source formatting; automatic native correction publication is not supported.
The central workflow validates an exact revision on a hosted runner without
consumer write credentials.

Full native validation remains mandatory even for documentation-only changes.
The incremental classifier is preparatory infrastructure, not authorization
to skip compilation or tests. Reduced native gates require a trusted baseline
and explicit build-dependency eligibility in a future release.
