# Webhook upgrade and certification

Deploy only a reviewed release from the trusted central repository. Keep the
existing service and database backup until certification succeeds.

## Upgrade

Stop the webhook service. Back up its unit, installed source, environment
configuration and SQLite state directory while stopped. Preserve credentials
and their permissions; never copy them into the repository.

Install the release's webhook/listener.py, forge_ci package and repositories.toml
in an administrator-owned directory. Configure PYTHONPATH to that directory,
FORGE_CI_TARGET_REPOSITORY to the central owner/repository, FORGE_CI_ACTOR to
the authorized GitHub actor, and FORGE_CI_REGISTRY to the installed registry.
Retain the existing systemd credentials and StateDirectory. The listener adds
its reservation table without deleting existing delivery records.

Restart the service and inspect its journal and loopback listener. Roll back
by stopping the service and restoring the previous code and unit configuration.
Preserve the current database, including reservations, unless a verified
database recovery is necessary.

## Certification

Use an explicitly authorized test consumer. Verify that a feature push does
not dispatch by default, an enabled default-branch push dispatches read-only
validation, and a manual request validates its exact SHA after a subsequent
push. Redeliver a signed event and verify that no additional run is created.
Verify that agent requests are rejected unless explicitly enabled. Inspect
the run's revision and ensure no correction commit was published.

## Ambiguous dispatch

The webhook uses a deterministic correlation title and retains reservations
when acceptance is uncertain. Redelivery checks the latest 100 workflow runs
for the exact title; an unresolved reservation returns HTTP 503 without
resubmitting. Confirmed rejection releases the reservation for retry.

For older or unresolved reservations, inspect GitHub run history and delivery
logs. Only after establishing that GitHub did not accept the dispatch, stop
the service and remove the exact repository, branch and SHA row from
push_revisions. Restart and redeliver. Never clear all reservations to recover
one request. Manual validation remains available independently.
