"""SignalMesh platform-level event and permission contracts."""

from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Dict, List, Mapping, Sequence


class PermissionLevel(str, Enum):
    READ = "read"
    WRITE = "write"
    ADMIN = "admin"


@dataclass(frozen=True)
class TenantContext:
    tenant_id: str
    user_id: str
    permissions: Sequence[str]

    def can(self, permission: PermissionLevel) -> bool:
        return permission.value in set(self.permissions)


@dataclass(frozen=True)
class EventEnvelope:
    tenant_id: str
    event_id: str
    source: str
    kind: str
    subject_ari: str
    occurred_at: datetime
    payload: Mapping[str, str]


@dataclass(frozen=True)
class PlatformContract:
    allowed_sources: Sequence[str]
    required_payload_fields: Mapping[str, Sequence[str]]
    indexed_permissions: Sequence[PermissionLevel]


def build_platform_contract() -> PlatformContract:
    """Return the baseline SignalMesh platform API/data contract."""

    return PlatformContract(
        allowed_sources=("jira", "confluence", "bitbucket", "atlas"),
        required_payload_fields={
            "work-item-updated": ("key", "status", "updated_by"),
            "page-published": ("page_id", "space_key", "author"),
            "pull-request-updated": ("repo", "pull_request_id", "state"),
            "project-status-updated": ("project_key", "health", "owner"),
        },
        indexed_permissions=(
            PermissionLevel.READ,
            PermissionLevel.WRITE,
            PermissionLevel.ADMIN,
        ),
    )


def route_key(envelope: EventEnvelope) -> str:
    """Return a stable partition key for tenant-aware stream routing."""

    return f"{envelope.tenant_id}:{envelope.kind}"


def validate_envelope(
    envelope: EventEnvelope,
    contract: PlatformContract,
) -> List[str]:
    errors: List[str] = []
    if not envelope.tenant_id.strip():
        errors.append("tenant_id is required")
    if not envelope.event_id.strip():
        errors.append("event_id is required")
    if envelope.source not in contract.allowed_sources:
        errors.append("source is not allowed")
    if not envelope.kind.strip():
        errors.append("kind is required")
    if not envelope.subject_ari.strip():
        errors.append("subject_ari is required")
    if envelope.occurred_at.tzinfo is None:
        errors.append("occurred_at must include timezone")

    required_fields = contract.required_payload_fields.get(envelope.kind, ())
    missing_fields = [
        field
        for field in required_fields
        if not str(envelope.payload.get(field, "")).strip()
    ]
    if missing_fields:
        errors.append(
            "payload missing required fields: " + ", ".join(missing_fields)
        )
    return errors


def projection_record(
    envelope: EventEnvelope,
    context: TenantContext,
) -> Dict[str, str]:
    """Build the normalized graph projection record for downstream APIs."""

    if context.tenant_id != envelope.tenant_id:
        raise ValueError("tenant context must match envelope tenant")
    if not context.can(PermissionLevel.READ):
        raise PermissionError("read permission is required for projection")

    return {
        "tenant_id": envelope.tenant_id,
        "event_id": envelope.event_id,
        "route_key": route_key(envelope),
        "source": envelope.source,
        "kind": envelope.kind,
        "subject_ari": envelope.subject_ari,
        "occurred_at": envelope.occurred_at.astimezone(timezone.utc).isoformat(),
    }
