"""Edge gateway lifecycle assembled from Parts 2-8 (Chapter 31)."""

from __future__ import annotations

import dataclasses
from datetime import UTC, datetime
from enum import StrEnum
from typing import Any

from opcua_toolkit.interfaces import GatewayHealth, HealthState


class GatewayPhase(StrEnum):
    """Explicit lifecycle; no component infers readiness from object construction."""

    CREATED = "created"
    STARTING = "starting"
    CONNECTED = "connected"
    MODEL_READY = "model_ready"
    SUBSCRIBING = "subscribing"
    RUNNING = "running"
    DEGRADED = "degraded"
    STOPPING = "stopping"
    STOPPED = "stopped"


_ALLOWED: dict[GatewayPhase, frozenset[GatewayPhase]] = {
    GatewayPhase.CREATED: frozenset((GatewayPhase.STARTING, GatewayPhase.STOPPING)),
    GatewayPhase.STARTING: frozenset(
        (GatewayPhase.CONNECTED, GatewayPhase.DEGRADED, GatewayPhase.STOPPING)
    ),
    GatewayPhase.CONNECTED: frozenset(
        (GatewayPhase.MODEL_READY, GatewayPhase.DEGRADED, GatewayPhase.STOPPING)
    ),
    GatewayPhase.MODEL_READY: frozenset(
        (GatewayPhase.SUBSCRIBING, GatewayPhase.DEGRADED, GatewayPhase.STOPPING)
    ),
    GatewayPhase.SUBSCRIBING: frozenset(
        (GatewayPhase.RUNNING, GatewayPhase.DEGRADED, GatewayPhase.STOPPING)
    ),
    GatewayPhase.RUNNING: frozenset((GatewayPhase.DEGRADED, GatewayPhase.STOPPING)),
    GatewayPhase.DEGRADED: frozenset((GatewayPhase.CONNECTED, GatewayPhase.STOPPING)),
    GatewayPhase.STOPPING: frozenset((GatewayPhase.STOPPED,)),
    GatewayPhase.STOPPED: frozenset((GatewayPhase.STARTING,)),
}


@dataclasses.dataclass(frozen=True, slots=True)
class GatewayTransition:
    """One audited lifecycle transition."""

    at: datetime
    source: GatewayPhase
    target: GatewayPhase
    reason: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe audit transition."""
        return {
            "at": self.at.isoformat(),
            "source": self.source.value,
            "target": self.target.value,
            "reason": self.reason,
        }


class EdgeGatewayState:
    """State machine and health projection for an assembled gateway process."""

    def __init__(self) -> None:
        self._phase = GatewayPhase.CREATED
        self._transitions: list[GatewayTransition] = []
        self._model: str | None = None
        self._buffer_available = True
        self._detail = ""

    @property
    def phase(self) -> GatewayPhase:
        """Current lifecycle phase."""
        return self._phase

    def transition(self, target: GatewayPhase, reason: str) -> GatewayTransition:
        """Move to a permitted phase; invalid jumps are deployment bugs."""
        if target not in _ALLOWED[self._phase]:
            raise ValueError(
                f"gateway phase transition {self._phase.value} -> {target.value} is not allowed"
            )
        row = GatewayTransition(datetime.now(UTC), self._phase, target, reason)
        self._transitions.append(row)
        self._phase = target
        self._detail = reason
        return row

    def mark_model_ready(self, model: str) -> GatewayTransition:
        """Record the selected companion/vendor model before subscriptions start."""
        self._model = model
        return self.transition(GatewayPhase.MODEL_READY, f"selected model {model}")

    def mark_degraded(self, reason: str) -> GatewayTransition:
        """Make a running/connecting gateway visibly non-ready without destroying state."""
        return self.transition(GatewayPhase.DEGRADED, reason)

    def set_buffer_available(self, *, available: bool) -> None:
        """Update whether the admission/storage path is presently usable."""
        self._buffer_available = available

    def health(self) -> GatewayHealth:
        """Project lifecycle into the Chapter 30 interface contract."""
        running = self._phase in (GatewayPhase.RUNNING, GatewayPhase.DEGRADED)
        return GatewayHealth(
            state=(
                HealthState.HEALTHY
                if self._phase is GatewayPhase.RUNNING
                else HealthState.DEGRADED
                if running
                else HealthState.UNHEALTHY
            ),
            connected=self._phase
            in (
                GatewayPhase.CONNECTED,
                GatewayPhase.MODEL_READY,
                GatewayPhase.SUBSCRIBING,
                GatewayPhase.RUNNING,
                GatewayPhase.DEGRADED,
            ),
            subscription_healthy=self._phase is GatewayPhase.RUNNING,
            buffer_available=self._buffer_available,
            model_selected=self._model,
            detail=self._detail,
        )

    def audit(self) -> tuple[GatewayTransition, ...]:
        """Ordered lifecycle evidence suitable for diagnostics."""
        return tuple(self._transitions)


__all__ = ["EdgeGatewayState", "GatewayPhase", "GatewayTransition"]
