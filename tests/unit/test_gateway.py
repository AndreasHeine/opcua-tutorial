"""Chapter 31 lifecycle invariants."""

import pytest

from opcua_toolkit import EdgeGatewayState, GatewayPhase, HealthState


def start_gateway() -> EdgeGatewayState:
    gateway = EdgeGatewayState()
    gateway.transition(GatewayPhase.STARTING, "load config")
    gateway.transition(GatewayPhase.CONNECTED, "session active")
    gateway.mark_model_ready("Pump companion")
    gateway.transition(GatewayPhase.SUBSCRIBING, "create monitored items")
    gateway.transition(GatewayPhase.RUNNING, "ready")
    return gateway


def test_health_is_ready_only_after_full_lifecycle() -> None:
    gateway = EdgeGatewayState()
    assert gateway.health().state is HealthState.UNHEALTHY
    assert start_gateway().health().state is HealthState.HEALTHY


def test_invalid_lifecycle_jump_is_refused_and_audited() -> None:
    gateway = EdgeGatewayState()
    with pytest.raises(ValueError, match="not allowed"):
        gateway.transition(GatewayPhase.RUNNING, "skip everything")
    assert gateway.phase is GatewayPhase.CREATED
    assert gateway.audit() == ()


def test_degradation_preserves_connection_and_model_evidence() -> None:
    gateway = start_gateway()
    gateway.mark_degraded("subscription deleted")
    health = gateway.health()
    assert health.state is HealthState.DEGRADED
    assert health.connected
    assert health.model_selected == "Pump companion"
    assert not health.subscription_healthy
