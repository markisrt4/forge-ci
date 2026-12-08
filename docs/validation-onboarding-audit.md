# Unified validation and onboarding

The registry is trusted engine policy. Consumer configuration does not grant
publication or agent dispatch permission.

## Repository lifecycle

Run `forge-ci repositories list` to inspect enrollment and
`forge-ci repositories audit` to check policy without changing it.
Use `forge-ci repositories discover --owner OWNER` to discover accessible
repositories. Discovery does not activate repositories or delete branches.

Use `forge-ci onboard OWNER/REPOSITORY --dry-run` to inspect the default
branch at its exact revision. Nested CMake projects are reported; language
detection is heuristic and must be reviewed.

For a mixed project, generate a proposal with:

```sh
forge-ci onboard OWNER/REPOSITORY --dry-run \
  --distribution OWNER/DISTRIBUTION --version VERSION \
  --module-root src/package --docs interfaces \
  --native-root native/src --cmake-directory native
```

Replace placeholders with the actual repository and published release.
Review existing configuration, dependency extras, CMake dependencies and
clang-format style before applying. Use --preflight for credential probes.
Use --apply to prepare a registry proposal, and --checkout with a verified
local consumer checkout to create missing provisioning files. Existing
divergent files are not overwritten. Enrollment does not enable corrections
or agent dispatch. Review the proposal before incorporating it into the
trusted registry.

## Validation and acceptance

Local static and quality aliases use the shared engine. Native static
validation includes formatting, build and analysis; full native validation
also runs CTest. Mixed validation runs both language gates.

Certification requires successful validation of the exact committed consumer
revision. A generated proposal is not certification. Verify Python, native
and mixed fixtures, existing consumers, and a newly enrolled repository
before publishing a release. Deployment credentials and live runner
availability must be verified separately.


## Hosted isolation

The hosted documentation and size gate validates the trusted static profile
before executing engine-owned validators. It rejects symlinked configuration,
module roots and exception files. Consumer architecture scripts belong in
the separate consumer execution gate, not the isolated documentation gate.
Successful documentation checks alone do not establish full static parity.
