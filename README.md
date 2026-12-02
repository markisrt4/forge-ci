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

## Asynchronous agent validation

After pushing a meaningful implementation batch, an agent with a repository-scoped
credential can request full read-only validation of its exact commit. The VPS
endpoint returns a GitHub run receipt without waiting and reuses the receipt for
the same repository and SHA. Retrieve results later with
`forge-ci report --run RUN_ID --concise` or the GitHub connector.
See the [agent dispatch setup](deployment/agent-dispatch.md).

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

## How Forge CI evaluates code

Both language families use the same quality interface. The following
comparison shows the full validation objectives, not a fixed execution order.

| Quality objective | Python | C / C++ |
| --- | --- | --- |
| Formatting | Ruff format --check | clang-format --dry-run --Werror |
| Static analysis | Ruff check, strict mypy | Compiler diagnostics, clang-tidy |
| Build | Python package build (libraries) | CMake, GCC or Clang |
| Unit tests | pytest | CTest |
| Documentation | Configured documentation validators, Doxygen | Optional Doxygen validation |
| Additional policy | Configured architecture and module-size checks | Compiler/configuration/sanitizer matrix |
| Result | Aggregate required checks | Aggregate required variants and checks |

```mermaid
flowchart TB
    A["Exact revision + forge-ci.toml"] --> B{"Language"}
    subgraph PY["Python"]
        direction TB
        P1["Ruff: lint and format"] --> P2["mypy: types"]
        P2 --> P3["pytest: tests"]
        P3 --> P4["Package build if required"]
        P4 --> P5["Configured documentation and policy"]
    end
    subgraph CPP["C / C++"]
        direction TB
        C1["clang-format: format"] --> C2["CMake + compiler: build"]
        C2 --> C3["clang-tidy: analysis"]
        C3 --> C4["CTest: tests"]
        C4 --> C5["Optional Doxygen"]
    end
    B --> PY
    B --> CPP
    PY --> G["Aggregate required results"]
    CPP --> G
    G --> R["PASS or FAIL"]
```

<div class="mermaid-legend">
Legend: rectangles are quality stages; diamond is language selection;
arrows show conceptual progression. Mixed projects require both paths.
Python stage order is policy-dependent; hosted Python jobs may run in parallel.
Native build, analysis and tests repeat for each configured variant.
</div>

### Python validation sequence

```mermaid
sequenceDiagram
    participant U as Developer / CI
    participant F as Forge CI
    participant T as Python tools
    U->>F: validate
    F->>F: Read policy and construct stage plan
    opt Strict policy
        F->>T: Check dependencies
        T-->>F: Result
    end
    loop Configured stages
        F->>T: Ruff / mypy / pytest / build / docs
        T-->>F: Exit status
    end
    F-->>U: Validation result
```

### Native validation sequence

```mermaid
sequenceDiagram
    participant U as Developer / CI
    participant F as Forge CI
    participant T as Native tools
    U->>F: validate
    F->>F: Read native policy and expand matrix
    F->>T: clang-format check
    T-->>F: Result
    loop Each variant, if formatting passes
        F->>T: CMake configure and build
        T-->>F: Result and compilation database
        opt Build passed
            F->>T: clang-tidy
            T-->>F: Result
            opt Analysis passed
                F->>T: CTest
                T-->>F: Result
            end
        end
    end
    opt Matrix passed and documentation configured
        F->>T: Doxygen validation
        T-->>F: Result
    end
    F-->>U: Aggregate validation result
```

### Centralized execution

```mermaid
sequenceDiagram
    participant D as Dispatch
    participant F as Forge CI authorization
    participant V as VPS
    participant H as Hosted Ubuntu
    D->>F: Repository, branch, expected SHA
    F->>F: Authorize and verify revision / language
    alt Python
        F->>V: Static quality checks
        V-->>F: Result
        F->>H: Required hosted validation jobs
        H-->>F: Results
    else C / C++ or mixed
        F->>H: Native workflow at exact SHA
        H->>H: Provision tools and isolated environment
        H->>H: Validate native or mixed policy
        H-->>F: Result
    end
    F->>F: Aggregate required results
    F-->>D: Gate result
```

These sequences summarize read-only full validation. Failed prerequisites
prevent dependent stages from running. Publication of Python corrections is a
separate authorized path. Native correction publication is disabled.
Centralized native consumer runtime verification remains pending.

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
