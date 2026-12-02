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
