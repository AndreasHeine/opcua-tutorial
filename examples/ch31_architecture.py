"""Chapter 31: the edge gateway lifecycle assembled from the reusable blocks.

Modes: offline
Learning goal: Make component readiness and restart/degradation phases explicit.
Invocation: uv run python examples/ch31_architecture.py
"""

from __future__ import annotations

import json

from _support import bullet, heading
from opcua_toolkit import EdgeGatewayState, GatewayPhase


def main() -> None:
    """Walk the lifecycle and expose final health/audit models."""
    gateway = EdgeGatewayState()
    gateway.transition(GatewayPhase.STARTING, "validated configuration")
    gateway.transition(GatewayPhase.CONNECTED, "secured session active")
    gateway.mark_model_ready("Pump companion")
    gateway.transition(GatewayPhase.SUBSCRIBING, "subscription rebuilt")
    gateway.transition(GatewayPhase.RUNNING, "buffer and outward interface ready")

    heading("1. Components have an ordered lifetime, not hidden readiness")
    bullet(json.dumps(gateway.health().as_dict(), sort_keys=True))
    heading("2. Every phase is an audit line consumed by Chapter 28 logging")
    for transition in gateway.audit():
        bullet(json.dumps(transition.as_dict(), sort_keys=True))


if __name__ == "__main__":
    main()
