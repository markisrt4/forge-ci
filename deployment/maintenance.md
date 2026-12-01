# VPS maintenance

Deploy from a clean trusted checkout with `bash scripts/deploy_vps_maintenance.sh`.
The daily systemd timer runs reporting only. Inspect reports using
`sudo journalctl -u forge-ci-maintenance.service`.

Run `sudo forge-ci-maintenance --dry-run` to list dangling image candidates.
The default warning and critical thresholds are 75 and 85 percent. Override
FORGE_DISK_WARNING and FORGE_DISK_CRITICAL in the service environment if needed.

Destructive maintenance is deliberately manual. Drain queued work, stop the
runner, independent worker and webhook, and ensure no provisioning or manual
validation can start throughout the maintenance window. Then run
`sudo env FORGE_OFFLINE_MAINTENANCE=confirmed forge-ci-maintenance --apply`.
Restart the previously active services after the operation.

The script refuses cleanup if known services are active or containers are
running. These checks are not a shared lock with provisioning; the operator
must enforce the offline window. The maintenance lock only serializes
maintenance invocations. Tagged images, volumes, environments, credentials,
job records and logs are not pruned. No automatic workspace or log deletion
is enabled until lifecycle-aware retention is implemented.
