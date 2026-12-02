# VPS maintenance

Deploy from a clean trusted checkout with `bash infrastructure/deploy_vps_maintenance.sh`.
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

## Storage coordination

Deploy both maintenance and the independent worker to initialize the persistent
storage lock. Independent validation holds a shared lock; individual image
build and provisioning commands hold exclusive locks. The lock file must never
be removed or replaced while services are running. The existing offline-window
requirement remains mandatory because legacy GitHub Actions jobs do not yet
participate. Do not enable scheduled destructive cleanup.

### Workload coordination rollout

Independent validation, provisioning and offline cleanup acquire the exclusive workload lock before the storage lock. Both lock files retain their inode across deployment. Initialization uses a dedicated root-owned /var/lib/forge-ci-locks directory without group or other write permissions. Do not remove the host-specific runner/worker conflict yet: legacy GitHub runner jobs do not acquire the workload lock. Keep destructive maintenance offline until runner coordination and cancellation behavior are verified.

Migration from the original storage lock requires an administrator-controlled offline window: stop and drain all runner, worker, webhook and provisioning operations before deploying both maintenance and worker scripts. Never run old and new lock paths concurrently. Leave the old inode untouched.

Offline dangling-image cleanup now retains images younger than 24 hours. The timer remains report-only. No tagged images, workspaces or logs are automatically removed.
