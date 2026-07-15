import unittest

from admin_console_contract import (
    IncidentControl,
    QuotaPolicy,
    ReplayJobRequest,
    SourceRegistration,
    admin_api_contract,
    validate_incident_control,
    validate_quota_policy,
    validate_replay_job,
    validate_source_registration,
)


class AdminConsoleContractTest(unittest.TestCase):
    def test_contract_exposes_expected_operator_controls(self):
        contract = admin_api_contract()

        self.assertIn("POST /tenants/{tenant_id}/sources", contract)
        self.assertIn("PUT /sources/{source_id}/quota", contract)
        self.assertIn("POST /sources/{source_id}/replay-jobs", contract)
        self.assertIn("POST /sources/{source_id}/incident-controls", contract)

    def test_source_registration_requires_identity_owner_and_events(self):
        registration = SourceRegistration(
            tenant_id="",
            source_id="jira-events",
            owner="",
            event_kinds=[],
        )

        self.assertEqual(
            validate_source_registration(registration),
            [
                "tenant_id is required",
                "owner is required",
                "at least one event kind is required",
            ],
        )

    def test_quota_policy_rejects_invalid_limits(self):
        policy = QuotaPolicy(
            source_id="jira-events",
            events_per_minute=0,
            replay_jobs_per_day=-1,
        )

        self.assertEqual(
            validate_quota_policy(policy),
            [
                "events_per_minute must be positive",
                "replay_jobs_per_day cannot be negative",
            ],
        )

    def test_replay_job_requires_bounded_event_range(self):
        request = ReplayJobRequest(
            tenant_id="tenant-1",
            source_id="jira-events",
            from_event_id="",
            to_event_id="evt-99",
            requested_by="operator-1",
        )

        self.assertEqual(
            validate_replay_job(request),
            ["from_event_id and to_event_id are required"],
        )

    def test_incident_control_allows_known_actions_only(self):
        control = IncidentControl(
            tenant_id="tenant-1",
            source_id="jira-events",
            action="drain",
            reason="incident response",
        )

        self.assertEqual(
            validate_incident_control(control),
            ["action must be pause, resume, or quarantine"],
        )


if __name__ == "__main__":
    unittest.main()
