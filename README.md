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
