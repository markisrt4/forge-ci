# Operate a centralized Forge CI repository

## Create the central repository

Create a GitHub repository in the same organization as the consumers. Put a reviewed
Forge CI revision on its protected `main` branch. Use `repositories.toml` in that
branch as the repository registry. Copy the structure in
[repositories.example.toml](../repositories.example.toml), replace the example
name with a consumer repository name and explicitly enable the branches you
intend to validate. Give registry changes the same review as workflow changes.

## Validate locally

From the central checkout, install the engine in an isolated environment and
point it at a consumer checkout. Run `forge-ci --repo ../sample-library init`
once if the consumer needs an initial policy, then review and commit the
generated policy in the consumer. For a configured consumer, run:

```sh
python -m venv .venv-quality
. .venv-quality/bin/activate
python -m pip install .
forge-ci --repo ../sample-library setup-tools
forge-ci --repo ../sample-library setup
python -m pip check
forge-ci --repo ../sample-library validate
```

Native projects also need the compiler, CMake or Make, and the native lint and
documentation tools required by their policy. Use
`forge-ci watch-ci RUN_ID --target-repo example-org/central-ci` to retrieve a
workflow report where available. The report command also accepts the central
repository in `FORGE_CI_TARGET_REPOSITORY`.

## Run on GitHub-hosted runners

Set the central repository variable `FORGE_CI_ACTOR` to the GitHub login
authorized to dispatch validation. An unset variable disables dispatch jobs.
Enable GitHub Actions and dispatch **Hosted consumer validation** from
`main` with the registered repository name, branch and exact tip commit SHA.
This workflow supports public consumers in the same organization. It uses
read-only permissions and runs the consumer's Forge CI policy on Ubuntu.

```sh
gh workflow run hosted-validation.yml -R example-org/central-ci --ref main \
  -f repository=sample-library -f branch=feature/ci-onboarding -f revision="$revision"
```

Use the run ID from GitHub Actions with `gh run watch RUN_ID --exit-status`.
Use a dedicated distribution repository if you operate the release workflows.
Set `FORGE_CI_DIST_REPOSITORY` to its `owner/repository` in GitHub Actions and
in the environment of callers of the checkout's bootstrap script.

## Optional VPS execution

[Infrastructure](../infrastructure/) contains the VPS administration scripts
and [deployment templates](../infrastructure/deployment/). The independent
worker retains its standard service unit, service account, state directory and
locking protocol. Set `FORGE_CI_OWNER` in the worker's systemd drop-in and in
the provisioning environment. Set `FORGE_CI_TARGET_REPOSITORY`, `FORGE_CI_ACTOR`
and `FORGE_CI_REGISTRY` in the webhook service environment. Use an absolute
path to a reviewed registry and install Forge CI in the interpreter that runs the
listener. Keep service credentials in systemd credentials and SSH keys in
host-local protected storage.

The specialized correction and VPS pipelines still use legacy consumer
profiles. Follow the [maintenance](../infrastructure/deployment/maintenance.md)
and [runner coordination](../infrastructure/deployment/runner-coordination.md)
documentation for an established installation. Keep the worker and runner
coordination pilots disabled unless you are conducting a separately authorized
pilot.
