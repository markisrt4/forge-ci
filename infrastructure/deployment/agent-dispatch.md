# On-demand agent validation

The dispatch service runs independently of the signed-push webhook on the VPS.
Publish only `POST /v1/validation-runs` through the existing HTTPS reverse proxy
to `127.0.0.1:8786`. Preserve the Authorization header and allow enough upstream
time for the GitHub App token exchange and dispatch (30 seconds). Use a 4 KiB
request body limit and keep credentials out of proxy logs.

## Provisioning

1. Create a GitHub App dedicated to agent validation with repository **Actions:
   read and write** and the required **Metadata: read** permission. Install it
   only on `example/forge-ci`. Set the central repository Actions variable
   `FORGE_AGENT_ACTOR` to the app login including the `[bot]` suffix. The app
   key stays on the VPS. Agent callers receive their own bearer credentials.
2. Install the trusted Forge CI checkout from `main` at
   `/opt/forge-ci-agent-dispatch`. Keep it writable only by the administrator.
   The service needs Python 3.11+, Git and OpenSSL. Deploy the current trusted
   `repositories.toml` both on GitHub and on the VPS.
3. Install these root-owned files with mode 0600 under `/etc/forge-ci`:
   - `agent-app.json` contains `client_id` (the GitHub App client ID) and
     `installation_id` (the numeric installation ID).
   - `agent-app.pem` contains the App private key.
   - `agent-grants.json` maps SHA-256 hex digests of bearer tokens to lists of
     permitted full repository names. Generate a distinct token per agent
     with `secrets.token_urlsafe(32)` and load it into the caller's secret store.
     The service hashes the exact token bytes, without a newline. Remove the
     corresponding digest and restart the service to revoke a token.
4. Create `/etc/forge-ci/agent-dispatch.env` with
   `FORGE_CI_TARGET_REPOSITORY=example/forge-ci`, substituting your actual central
   repository. Agent dispatch is disabled unless `agent_dispatch = true` is set
   for the consumer in the trusted registry. Install and start `forge-ci-agent-dispatch.service`. Update the server URL
   in the [OpenAPI schema](agent-dispatch.openapi.yaml) for clients that can
   import an authenticated HTTP action. Configure the bearer token in the
   client credential store. Shell-capable agents can use the same HTTPS route.

GitHub grants Actions write at repository scope. The proxy fixes the workflow,
ref and validation mode. The workflow verifies the App actor and registry and
keeps the agent path away from correction publication and commit-status writes.
List exact trusted branches in `agent_branches` for each repository that opts
in to agent validation. For example, an opted-in registry can permit
`example/OpenRoadCode` on `feature/noaa-rf-weather-provider`, subject to a
matching agent grant. The requested commit must contain a valid
`forge-ci.toml` describing its validation pipeline.

## Dispatch and retrieve

Send a JSON object with `repository` (full owner/name), `branch` and `sha`
(the full pushed commit SHA). Dispatch after a meaningful batch. With the endpoint
in `FORGE_DISPATCH_URL` and the agent credential in `FORGE_AGENT_TOKEN`, run:

```sh
printf 'Authorization: Bearer %s\n' "$FORGE_AGENT_TOKEN" |
  curl --silent --show-error --fail-with-body --header @- \
    --json '{"repository":"example/OpenRoadCode","branch":"feature/noaa-rf-weather-provider","sha":"REPLACE_WITH_FULL_PUSHED_SHA"}' \
    "$FORGE_DISPATCH_URL/v1/validation-runs"
```

A 202 response
contains `run_id`, `url`, `repository`, `branch`, `sha` and `duplicate: false`.
The workflow verifies that the SHA is on the named branch and checks out that
commit, including when new commits have since advanced the branch. A repeated
request for the same repository and SHA returns the original receipt with
`duplicate: true` (HTTP 200).

Use a separate read-authorized GitHub connection for status and reporting.
In a shell, use `gh run view RUN_ID -R example/forge-ci --json status,conclusion,url`.
Once complete, run `forge-ci report --run RUN_ID --concise` or fetch the
`forge-ci-report` artifact using the GitHub connector. The concise mode keeps
the sanitized report files for deeper investigation. Watching is optional.
GitHub's existing rerun controls can retry a known run after infrastructure
failure.

The service commits a SQLite reservation before contacting GitHub. If GitHub
accepts a request but the receipt cannot be saved, the service returns HTTP 503
with a request ID. A repeat request checks the most recent 100 workflow runs
for the exact correlation title and recovers a matching receipt without
resubmitting. If it is still unresolved, match the request ID in the run title for
`ruff-quality.yml` on `main`. With the service stopped, an administrator can
record the verified run ID in `agent_runs.run_id` for that exact `request_id` in
the service state database (`runs.sqlite3`). Clear a reservation only after
establishing that GitHub did not accept it. Keep the database across deployments
to preserve deduplication.
