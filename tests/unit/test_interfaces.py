"""Chapter 30 outward interface contracts."""

from datetime import UTC, datetime

import pytest
from asyncua import ua

from opcua_toolkit import (
    GatewayHealth,
    HealthState,
    OutboundGate,
    OutboundMessage,
    QualitySample,
)


def sample(value: float = 1.0) -> QualitySample:
    now = datetime(2026, 1, 1, tzinfo=UTC)
    return QualitySample(ua.NodeId("Temperature", 2), value, ua.StatusCode(), now, now, now)


def test_health_maps_degradation_to_non_2xx() -> None:
    health = GatewayHealth(
        state=HealthState.DEGRADED,
        connected=False,
        subscription_healthy=False,
        buffer_available=True,
        detail="reconnecting",
    )
    assert health.http_status == 503
    assert health.as_dict()["state"] == "degraded"


def test_message_id_is_stable_for_the_same_complete_sample() -> None:
    first = OutboundMessage.from_sample(sample())
    second = OutboundMessage.from_sample(sample())
    assert first.message_id == second.message_id
    assert first.quality == "good"


def test_replay_flag_does_not_change_message_id() -> None:
    normal = OutboundMessage.from_sample(sample())
    replay = OutboundMessage.from_sample(sample(), replayed=True)
    assert normal.message_id == replay.message_id
    assert replay.replayed


def test_outbound_gate_is_bounded_and_fifo() -> None:
    gate = OutboundGate(2)
    first = OutboundMessage.from_sample(sample(1))
    second = OutboundMessage.from_sample(sample(2))
    assert gate.offer(first)
    assert gate.offer(second)
    assert not gate.offer(first)
    assert gate.drain(1) == (first,)
    assert gate.pending == 1


def test_invalid_gate_capacity_is_refused() -> None:
    with pytest.raises(ValueError, match="at least one"):
        OutboundGate(0)
