"""SignalMesh tenant administration API and data contracts.

This module captures the implementation-facing contract for source
registration, quota management, replay requests, and incident controls.
"""

from dataclasses import dataclass
from typing import Dict, List, Sequence


VALID_INCIDENT_ACTIONS = {"pause", "resume", "quarantine"}


@dataclass(frozen=True)
class SourceRegistration:
    tenant_id: str
    source_id: str
    owner: str
    event_kinds: Sequence[str]
    enabled: bool = True


@dataclass(frozen=True)
class QuotaPolicy:
    source_id: str
    events_per_minute: int
    replay_jobs_per_day: int


@dataclass(frozen=True)
class ReplayJobRequest:
    tenant_id: str
    source_id: str
    from_event_id: str
    to_event_id: str
    requested_by: str


@dataclass(frozen=True)
class IncidentControl:
    tenant_id: str
    source_id: str
    action: str
    reason: str


def admin_api_contract() -> Dict[str, Dict[str, str]]:
    """Return the externally visible admin API contract."""

    return {
        "POST /tenants/{tenant_id}/sources": {
            "request": "SourceRegistration",
            "response": "SourceRegistration",
            "purpose": "register or update an event source",
        },
        "PUT /sources/{source_id}/quota": {
            "request": "QuotaPolicy",
            "response": "QuotaPolicy",
            "purpose": "set source ingestion and replay limits",
        },
        "POST /sources/{source_id}/replay-jobs": {
            "request": "ReplayJobRequest",
            "response": "ReplayJobAccepted",
            "purpose": "request bounded replay for an event range",
        },
        "POST /sources/{source_id}/incident-controls": {
            "request": "IncidentControl",
            "response": "IncidentControlAccepted",
            "purpose": "pause, resume, or quarantine source traffic",
        },
    }


def validate_source_registration(registration: SourceRegistration) -> List[str]:
    errors: List[str] = []
    if not registration.tenant_id.strip():
        errors.append("tenant_id is required")
    if not registration.source_id.strip():
        errors.append("source_id is required")
    if not registration.owner.strip():
        errors.append("owner is required")
    if not registration.event_kinds:
        errors.append("at least one event kind is required")
    if any(not event_kind.strip() for event_kind in registration.event_kinds):
        errors.append("event kinds must be non-empty")
    return errors


def validate_quota_policy(policy: QuotaPolicy) -> List[str]:
    errors: List[str] = []
    if not policy.source_id.strip():
        errors.append("source_id is required")
    if policy.events_per_minute <= 0:
        errors.append("events_per_minute must be positive")
    if policy.replay_jobs_per_day < 0:
        errors.append("replay_jobs_per_day cannot be negative")
    return errors


def validate_replay_job(request: ReplayJobRequest) -> List[str]:
    errors: List[str] = []
    if not request.tenant_id.strip():
        errors.append("tenant_id is required")
    if not request.source_id.strip():
        errors.append("source_id is required")
    if not request.from_event_id.strip() or not request.to_event_id.strip():
        errors.append("from_event_id and to_event_id are required")
    if not request.requested_by.strip():
        errors.append("requested_by is required")
    return errors


def validate_incident_control(control: IncidentControl) -> List[str]:
    errors: List[str] = []
    if not control.tenant_id.strip():
        errors.append("tenant_id is required")
    if not control.source_id.strip():
        errors.append("source_id is required")
    if control.action not in VALID_INCIDENT_ACTIONS:
        errors.append("action must be pause, resume, or quarantine")
    if not control.reason.strip():
        errors.append("reason is required")
    return errors
