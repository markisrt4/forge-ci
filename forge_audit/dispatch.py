"""Adapt authorized audit requests to shared execution persistence."""

from forge_audit.authorization import AuditRequest
from forge_core.persistence import ExecutionKey, ExecutionStore


def reserve(store: ExecutionStore, request: AuditRequest) -> tuple[str, bool]:
    """Reserve an audit using the backend-independent execution contract."""
    return store.reserve(
        ExecutionKey(
            capability="audit",
            installation_id=request.installation_id,
            repository_id=request.repository_id,
            sha=request.sha,
            scope=request.scope,
            base_sha=request.base_sha or "",
        )
    )
