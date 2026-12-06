# Runner coordination pilot

The job-start hook starts a detached holder with a Linux pidfd for the actual
Runner.Worker process. It acquires workload then shared storage and acknowledges
the hook only after both are acquired. The holder remains until worker exit,
including ordinary cancellation. The runner listener does not hold locks.

This is a pilot, not authorization to remove the existing service conflict.
Verify hook ancestry and runner process cleanup on the actual host, including
forced cancellation, runner restart and orphaned Podman containers. A worker
exit does not prove that all descendant workloads have exited. A killed holder
also releases its locks independently of the worker. Keep offline maintenance
and the existing service conflict until those failure modes are addressed.
Do not install the hook over an existing job-start hook without reviewing it.
The recovery drop-in is portable and does not change resource limits.

## Controlled pilot deployment

Drain and stop the runner, worker and webhook and prevent manual provisioning.
Run `FORGE_OFFLINE_MAINTENANCE=confirmed bash infrastructure/deploy_vps_runner_pilot.sh RUNNER_UNIT` with the actual existing runner unit. The installer preserves the service conflict and refuses existing job-start hooks. It does not start services or migrate the independent worker. Review the runner installation's .env file for existing hooks before running the installer. Restore the runner and webhook only for pilot testing. To roll back, stop the runner and remove the installed forge-coordination.conf drop-in, reload systemd and restore the prior services.

Do not enable simultaneous services based on this pilot. A host-level durable ownership mechanism and orphan cleanup verification are still required.

## Supported conservative operating mode

Until simultaneous operation is certified, keep the systemd conflict. Worker deployment refuses to implicitly stop an active conflicting runner. Use FORGE_INSTALL_ONLY=1 to install without starting the worker (drain the worker first). For an explicit handoff, drain and stop both engines, prevent new submissions and provisioning, then run FORGE_OFFLINE_MAINTENANCE=confirmed bash infrastructure/switch_vps_engine.sh RUNNER_UNIT runner (or independent). The handoff checks both locks and running containers. The administrator must maintain the offline window until startup completes. This is not automatic scheduling or a guarantee of simultaneous availability.

Independent validation now rejects leftover forge-vps- containers before starting and verifies removal before deleting its workspace. Cleanup failures return infrastructure error and retain the workspace for inspection. This protects subsequent independent jobs, not arbitrary runner descendants or provisioning; retain the existing service conflict.

## Persistent admission experiment

The runner holder creates admission/runner.pending before acknowledging a job.
The marker deliberately survives even normal completion until offline operator
reconciliation. Shell workload admission refuses this marker. This is a
fail-closed experiment, not a usable unattended runner configuration: do not
install the hook in production. To reconcile, drain and stop both engines,
verify all descendants and containers are gone, prevent manual submissions,
and remove the empty marker directory as administrator. Trusted workloads
share the service account; this is not a malicious-workload security boundary.
Automatic safe reconciliation and independent crash markers remain pending.

Independent validation creates independent.pending under the workload lock before
allocating a workspace. Verified container removal and workspace cleanup precede
marker removal. Both admission paths reject either outstanding marker. An
interrupted independent job requires offline reconciliation, including inspection
of its workspace. Runner markers still require offline reconciliation; worker
exit alone cannot certify descendant cleanup.

## Offline recovery command

After draining and stopping all engines, inspect remaining processes, containers
and abandoned workspaces. Prevent new manual work throughout recovery. Only after
verifying descendants are gone, run:

```bash
sudo env FORGE_OFFLINE_MAINTENANCE=confirmed FORGE_DESCENDANTS_VERIFIED=confirmed bash infrastructure/reconcile_vps_admission.sh
```

The command takes both locks, checks service state and refuses any remaining
Podman containers (including stopped containers). It removes only empty marker
directories. It does not prove descendant absence itself or delete workspaces.
This is manual recovery, not unattended runner reconciliation.
