# Forge CI 0.10.2 development audit

Tracking: MAR-104. Baseline: 468881781e6d6147bee995e7d9136caab90c6e80.

## Existing implementation

- Python CLI: validate, validate --static-only, fix, individual stages, setup, init.
- Existing aggregation, clipboard, Termux detection and safe publication should be reused.
- Local policy: forge-ci.toml, policy.py and python_adapter.py.
- Hosted static policy: repositories.toml, scripts/static_gate.sh and static-validation.yml. This independently selects documentation, roots, exceptions and Mermaid policy.
- Native validation uses native_matrix and native adapter; static-only is not currently supported.
- OpenRoadCode PR #74 head 8438dcb727f97af1dfac689869835ee51389c24d already declares interface contracts, module size, Markdown, Mermaid and architecture checks locally. The reported local pytest/Ruff/mypy sequence did not establish that the complete local gate was executed.

## Implementation sequence

1. Preserve existing CLI behavior; expose static and quality aliases.
2. Extract a shared validated static plan usable by the isolated hosted runner and local CLI; preserve trusted registry constraints and container isolation. Reject policy conflicts explicitly.
3. Audit logging and architecture checks and add Git whitespace checks covering committed revisions and local changes. Define explicit applicability and skipped reasons.
4. Consolidate hosted typing, lint and unit policy with local implementation. Preserve matrix and hardware distinctions, aggregate diagnostics and Termux support.
5. Implement discovery, credential preflight, dry-run, idempotent onboarding and exact-revision certification for Python and native repositories.
6. Test parity against PR #74, all five Python consumers and native fixtures; certify new repository onboarding before release.

## Current limitations

The initial aliases only expose existing behavior; they do not establish parity. Native static-only remains unsupported. No release or production deployment is authorized by this commit.
