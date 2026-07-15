"""SignalMesh stream routing, replay, and pressure-control contracts."""

from dataclasses import dataclass
from typing import List


@dataclass(frozen=True)
class ConsumerRoute:
    topic: str
    consumer_id: str
    max_inflight: int
    max_lag: int
    replay_enabled: bool = True


@dataclass(frozen=True)
class PressureReading:
    consumer_id: str
    inflight: int
    lag: int
    failure_rate: float


@dataclass(frozen=True)
class ReplayBatch:
    consumer_id: str
    start_offset: int
    end_offset: int


@dataclass(frozen=True)
class BackpressurePolicy:
    lag_pause_ratio: float = 0.8
    failure_pause_threshold: float = 0.05

    def dispatch_capacity(
        self,
        route: ConsumerRoute,
        pressure: PressureReading,
    ) -> int:
        """Return how many additional events can be dispatched safely."""

        errors = validate_route(route)
        errors.extend(validate_pressure(route, pressure))
        if errors or self.should_pause(route, pressure):
            return 0
        return max(route.max_inflight - pressure.inflight, 0)

    def should_pause(
        self,
        route: ConsumerRoute,
        pressure: PressureReading,
    ) -> bool:
        """Return whether the consumer should stop receiving new events."""

        if pressure.failure_rate >= self.failure_pause_threshold:
            return True
        if route.max_lag <= 0:
            return True
        return pressure.lag >= route.max_lag * self.lag_pause_ratio

    def plan_replay(
        self,
        route: ConsumerRoute,
        start_offset: int,
        end_offset: int,
        batch_size: int,
    ) -> List[ReplayBatch]:
        """Split a replay range into deterministic, bounded batches."""

        if not route.replay_enabled:
            raise ValueError("replay is disabled for this route")
        if start_offset < 0 or end_offset < start_offset:
            raise ValueError("replay offsets must form a positive range")
        if batch_size <= 0:
            raise ValueError("batch_size must be positive")

        batches: List[ReplayBatch] = []
        cursor = start_offset
        while cursor <= end_offset:
            batch_end = min(cursor + batch_size - 1, end_offset)
            batches.append(
                ReplayBatch(
                    consumer_id=route.consumer_id,
                    start_offset=cursor,
                    end_offset=batch_end,
                )
            )
            cursor = batch_end + 1
        return batches


def validate_route(route: ConsumerRoute) -> List[str]:
    errors: List[str] = []
    if not route.topic.strip():
        errors.append("topic is required")
    if not route.consumer_id.strip():
        errors.append("consumer_id is required")
    if route.max_inflight <= 0:
        errors.append("max_inflight must be positive")
    if route.max_lag <= 0:
        errors.append("max_lag must be positive")
    return errors


def validate_pressure(
    route: ConsumerRoute,
    pressure: PressureReading,
) -> List[str]:
    errors: List[str] = []
    if pressure.consumer_id != route.consumer_id:
        errors.append("pressure reading must match the route consumer_id")
    if pressure.inflight < 0:
        errors.append("inflight cannot be negative")
    if pressure.lag < 0:
        errors.append("lag cannot be negative")
    if pressure.failure_rate < 0 or pressure.failure_rate > 1:
        errors.append("failure_rate must be between 0 and 1")
    return errors
