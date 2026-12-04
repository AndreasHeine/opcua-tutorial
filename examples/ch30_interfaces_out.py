"""Chapter 30: a gateway publishes health and data envelopes without coupling transports.

Modes: offline
Learning goal: Hand transport-neutral health and data envelopes to an outward adapter.
Invocation: uv run python examples/ch30_interfaces_out.py
"""

from __future__ import annotations

import json
from datetime import UTC, datetime

from asyncua import ua

from _support import bullet, heading
from opcua_toolkit import (
    GatewayHealth,
    HealthState,
    OutboundGate,
    OutboundMessage,
    QualitySample,
)


def main() -> None:
    """Build a health response and two transport batches from complete samples."""
    heading("1. Health payload is independent of REST or messaging framework")
    health = GatewayHealth(
        HealthState.DEGRADED,
        connected=True,
        subscription_healthy=False,
        buffer_available=True,
        model_selected="Pump companion",
        detail="rebuilding subscription",
    )
    bullet(f"HTTP status candidate={health.http_status}")
    bullet(json.dumps(health.as_dict(), sort_keys=True))

    now = datetime.now(UTC)
    sample = QualitySample(ua.NodeId("Temperature", 2), 61.5, ua.StatusCode(), now, now, now)
    gate = OutboundGate(capacity=100)
    gate.offer(OutboundMessage.from_sample(sample))
    heading("2. A transport batch carries quality and an idempotency key")
    bullet(json.dumps(gate.drain()[0].as_dict(), sort_keys=True))


if __name__ == "__main__":
    main()
