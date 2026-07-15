import unittest
from datetime import datetime, timezone

from signalmesh_platform_contract import (
    EventEnvelope,
    PermissionLevel,
    TenantContext,
    build_platform_contract,
    projection_record,
    route_key,
    validate_envelope,
)


class SignalMeshPlatformContractTest(unittest.TestCase):
    def setUp(self):
        self.contract = build_platform_contract()
        self.envelope = EventEnvelope(
            tenant_id="tenant-1",
            event_id="evt-123",
            source="jira",
            kind="work-item-updated",
            subject_ari="ari:cloud:jira::issue/123",
            occurred_at=datetime(2026, 7, 15, 9, 30, tzinfo=timezone.utc),
            payload={
                "key": "PLAT-33522",
                "status": "To Do",
                "updated_by": "user-1",
            },
        )

    def test_route_key_partitions_by_tenant_and_kind(self):
        self.assertEqual(route_key(self.envelope), "tenant-1:work-item-updated")

    def test_valid_envelope_passes_contract_validation(self):
        self.assertEqual(validate_envelope(self.envelope, self.contract), [])

    def test_envelope_validation_reports_contract_gaps(self):
        envelope = EventEnvelope(
            tenant_id="tenant-1",
            event_id="evt-124",
            source="unknown",
            kind="work-item-updated",
            subject_ari="",
            occurred_at=datetime(2026, 7, 15, 9, 30),
            payload={"key": "PLAT-33522"},
        )

        self.assertEqual(
            validate_envelope(envelope, self.contract),
            [
                "source is not allowed",
                "subject_ari is required",
                "occurred_at must include timezone",
                "payload missing required fields: status, updated_by",
            ],
        )

    def test_projection_requires_matching_read_context(self):
        context = TenantContext(
            tenant_id="tenant-1",
            user_id="user-1",
            permissions=(PermissionLevel.READ.value,),
        )

        record = projection_record(self.envelope, context)

        self.assertEqual(record["event_id"], "evt-123")
        self.assertEqual(record["route_key"], "tenant-1:work-item-updated")

    def test_projection_rejects_missing_read_permission(self):
        context = TenantContext(
            tenant_id="tenant-1",
            user_id="user-1",
            permissions=(),
        )

        with self.assertRaises(PermissionError):
            projection_record(self.envelope, context)


if __name__ == "__main__":
    unittest.main()
