# Six-consumer documentation assessment for Forge CI 0.10.3

Assessment date: 2026-12-08. Sources: GitHub default-branch
`forge-ci.toml` files and recursive repository trees, reviewed without
executing consumer code. This is a **configuration and repository-inventory
assessment**, not Doxygen, interface, Mermaid, Markdown, unit-test, or hosted-CI
certification.

## Shared requirements

All six consumers are Python repositories and should set:

```toml
[documentation]
doxygen_docstrings = true
interface_contracts = true
markdown_links = true
mermaid_legends = true
mermaid_legend_class = "forge-diagram-legend"
```

Preserve existing `quality.module_root`, architecture checks, Doxygen
generation settings, module-size exceptions, CI policies, and enabled flags.
The trusted central registry now specifies both documentation validators. To
pass hosted static policy comparison, each consumer must adopt the explicit
documentation settings on its **existing authorized working branch** before
certification. Do not change behavior or public interfaces.

| Consumer | Default branch | Python files in tree | Interface files (`*_if.py`) | Current configuration finding | Quality workflow inventory |
| --- | --- | ---: | ---: | --- | --- |
| OpenRoadCode | master | 2288 | 189 | Interface contracts enabled; Doxygen docstrings not enabled. Preserve UI architecture checks and app profile. | `quality-checks.yml`, `python-unit-tests.yml` and other workflows; no `forge-quality.yml` |
| libSDRForge | main | 335 | 5 | Doxygen root configured; interface contracts not enabled. | `forge-quality.yml` |
| libMusicForge | main | 32 | 0 | Doxygen root configured; interface contracts not enabled. No matching `*_if.py` files in the default-branch inventory. | `forge-quality.yml` |
| libNetworkForge | main | 97 | 3 | Interface contracts enabled; Doxygen docstrings not enabled. | `forge-quality.yml` |
| libWeatherForge | main | 56 | 6 | Interface contracts enabled; Doxygen generation does **not** imply Python Doxygen docstring validation. | `release.yml`; no `forge-quality.yml` |
| libNavigationForge | main | 55 | 4 | Doxygen root configured; interface contracts not enabled. Documentation commit `cc4ea1e` is contained in `main`. | `forge-quality.yml` and `quality.yml` |

Counts include tests and other tracked Python files, not just documented
source modules. The interface count is a filename inventory, not a contract
compliance count. All repository trees returned `truncated = false`.

## Outstanding consumer validation

- Review Doxygen documentation for public modules, classes, functions, and
  methods against the actual source-tree root; do not assume a configured
  Doxygen generator covers the Python contract checker.
- Run the interface contract validator for each applicable `*_if.py`.
  Retaining the check when a repository contains no interface files is safe.
- Validate Markdown local links and anchors and Mermaid legend semantics.
- Review the consumer's quality workflow and dependency provisioning. In
  particular, OpenRoadCode and libWeatherForge do not have a workflow named
  `forge-quality.yml` on their default branches; determine whether their
  existing workflows provide equivalent validation before adding one.
- Run full 0.10.3 gates under maintainer control, at exact revisions, before
  certifying consumers or updating release pins.

## libNavigationForge merge verification

The documented `cc4ea1e` Doxygen migration commit is an ancestor of
`main` as observed on 2026-12-08; `main` was one commit ahead.
The former onboarding branch was absent from branch search. Do **not** repeat
the already-merged 40-module migration. Verify any additional semantic
requirements and contract diagnostics on the retained default branch or an
authorized existing working branch.

## Publication boundary

This assessment does not authorize repository activation, consumer merges,
Forge CI release publication, or the full quality gate. Maintainer approval
and certification remain required.


## Workflow and dependency provisioning review

The default-branch workflow and `pyproject.toml` contents were also
inspected without running workflows.

- **OpenRoadCode:** `quality-checks.yml` invokes the pinned Forge CI
  installer, shared `forge-ci docs`, typed/static checks, and UI boundary and
  documentation inventory checks. It installs dependencies via
  `ci/setup_quality_env.sh`; documentation, logging, and general checks are
  skipped for draft PRs. No `[project.optional-dependencies]` table exists.
- **libSDRForge:** `forge-quality.yml` runs on PR, main pushes, and manual
  dispatch, with Python 3.11–3.13. It invokes `scripts/setup_quality_env.sh`,
  the shared docs/static checks, unit tests, builds, and Doxygen generation
  on Python 3.13. `pyproject.toml` declares `dev` and `quality` extras.
  An explicit `profile = "library"` is still needed.
- **libMusicForge:** Same three-version quality workflow and
  `scripts/setup_quality_env.sh`, with `dev` and `quality` extras and
  documentation generation on Python 3.13.
- **libNetworkForge:** Three-version PR/main/manual shared quality workflow,
  provisioned by `ci/setup_quality_env.sh`; declares `dev` but not
  `quality` extras. Preserve that existing provisioning behavior.
- **libWeatherForge:** Only `release.yml` was found; it performs a release
  build and smoke test, not a PR documentation or full shared quality gate.
  `pyproject.toml` declares `dev`, `quality`, `api`, `moon`, and
  `radar` extras, matching the trusted registry. Add/review initial PR
  validation before 0.10.3 certification.
- **libNavigationForge:** `quality.yml` runs Ruff check/format, strict mypy,
  pytest, and pip dependency checks. `forge-quality.yml` runs on PRs and
  manual dispatch; it uses the pinned installer and `forge-ci setup` with
  no extras, consistent with its `pyproject.toml` (no declared optional
  extras).

These findings are workflow *configuration* observations. Their actual
execution status, CI quality results, Markdown links, Mermaid diagrams,
Doxygen semantics, and interface contracts remain unverified.
