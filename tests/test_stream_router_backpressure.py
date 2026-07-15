import unittest

from stream_router_backpressure import (
    BackpressurePolicy,
    ConsumerRoute,
    PressureReading,
    validate_pressure,
    validate_route,
)


class StreamRouterBackpressureTest(unittest.TestCase):
    def setUp(self):
        self.route = ConsumerRoute(
            topic="normalized-events",
            consumer_id="recommendations",
            max_inflight=100,
            max_lag=1_000,
        )
        self.policy = BackpressurePolicy()

    def test_dispatch_capacity_uses_remaining_inflight_budget(self):
        pressure = PressureReading(
            consumer_id="recommendations",
            inflight=35,
            lag=100,
            failure_rate=0.0,
        )

        self.assertEqual(
            self.policy.dispatch_capacity(self.route, pressure),
            65,
        )

    def test_dispatch_pauses_when_lag_crosses_policy_threshold(self):
        pressure = PressureReading(
            consumer_id="recommendations",
            inflight=10,
            lag=800,
            failure_rate=0.0,
        )

        self.assertTrue(self.policy.should_pause(self.route, pressure))
        self.assertEqual(
            self.policy.dispatch_capacity(self.route, pressure),
            0,
        )

    def test_replay_plan_splits_range_into_bounded_batches(self):
        batches = self.policy.plan_replay(
            self.route,
            start_offset=10,
            end_offset=24,
            batch_size=6,
        )

        self.assertEqual(
            [(batch.start_offset, batch.end_offset) for batch in batches],
            [(10, 15), (16, 21), (22, 24)],
        )

    def test_route_validation_rejects_missing_contract_fields(self):
        route = ConsumerRoute(topic="", consumer_id="", max_inflight=0, max_lag=0)

        self.assertEqual(
            validate_route(route),
            [
                "topic is required",
                "consumer_id is required",
                "max_inflight must be positive",
                "max_lag must be positive",
            ],
        )

    def test_pressure_validation_requires_matching_consumer(self):
        pressure = PressureReading(
            consumer_id="search",
            inflight=-1,
            lag=-1,
            failure_rate=1.5,
        )

        self.assertEqual(
            validate_pressure(self.route, pressure),
            [
                "pressure reading must match the route consumer_id",
                "inflight cannot be negative",
                "lag cannot be negative",
                "failure_rate must be between 0 and 1",
            ],
        )


if __name__ == "__main__":
    unittest.main()
