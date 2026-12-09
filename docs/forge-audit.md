# Forge Audit

Forge Audit is the privacy inspection component of ForgeMetalWare.
The existing forge-ci distribution and executable remain compatible.

## Local usage

Install the distribution and run:

```sh
forge-audit scan --full --format json
forge-audit scan --changed --base origin/main
forge-audit scan --history --commit-metadata
forge-audit scan --full --all-repositories repositories.toml --checkout-root "$HOME/src"
```

Supply private identity strings through the newline-separated
FORGE_AUDIT_IDENTITIES environment variable from a trusted local source.
Never commit the private profile or expose it to untrusted pull request code.

An explicit trusted TOML policy may set:

```toml
[privacy]
fail_on = "high"
disabled_detectors = []
```

Use --policy to select the policy and --gitleaks-config to enable an
installed Gitleaks executable with trusted configuration.

Exit codes: 0 means no threshold violation, 1 means a threshold violation,
and 2 means incomplete coverage or execution failure.

## Coverage limitations

History covers locally reachable refs, not remote-only or deleted refs.
Unsupported binaries, oversized files and unreadable files are incomplete.
Image inspection flags metadata containers, not verified GPS coordinates.
Registry scanning requires existing local checkouts and currently emits
one report per repository. Registry entries are included regardless of
their CI enabled flag.

## Trusted execution

Run the installed scanner from a trusted revision outside untrusted
checkout code. Do not import or execute consumer modules. Keep private
profiles and policies outside consumer repositories. Do not publish raw
subprocess output or matched values. Candidate filenames and historical
object identifiers also require review before public reporting.

GitHub App orchestration and required quality gates are not yet enabled.
