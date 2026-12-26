# Release candidate preparation (0.12.4)

Run `forge-release prepare-candidate --bump patch` from a clean source checkout.
Use minor, major, or `--version X.Y.Z` instead as needed. Review the exact
approval challenge and repeat the command with its approval token.

The selected ecosystem profile may configure `policy.release_branch_prefix`
(default release/) and `policy.branch` (default main). Preparation creates a
local candidate branch from the configured base or reuses the checked-out
candidate branch. Existing branches must be selected explicitly. Local tags
and origin tags are checked; divergent remote candidate branches are rejected.
Without origin, preparation is local-only. Remote checks are repeated after
approval. Preparation modifies pyproject.toml but does not commit, push,
qualify, tag or publish. Review and commit metadata separately.

The interactive release dashboard offers Prepare candidate and distinguishes
installed distribution, published release and checkout metadata.

## 0.12.4 changes

- Native Termux Ruff resolution and managed environment reconciliation.
- Source scope and policy preflight diagnostics.
- Same-version VCS dependency provenance repair.
- Action-specific release help and approval-gated candidate preparation.

Qualification and publication remain separate operations.
