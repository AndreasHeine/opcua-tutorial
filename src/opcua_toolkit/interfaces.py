"""Transport-neutral outward gateway interfaces (Chapter 30)."""

from __future__ import annotations

import dataclasses
import hashlib
import json
from datetime import datetime
from enum import StrEnum
from typing import Any

from opcua_toolkit.quality import QualitySample


class HealthState(StrEnum):
    """HTTP/queue-independent health state for downstream interfaces."""

    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


@dataclasses.dataclass(frozen=True, slots=True)
class GatewayHealth:
    """Compact health payload safe to expose outside the OPC UA process."""

    state: HealthState
    connected: bool
    subscription_healthy: bool
    buffer_available: bool
    model_selected: str | None = None
    detail: str = ""

    @property
    def http_status(self) -> int:
        """Map health state to a conventional liveness/readiness status."""
        return 200 if self.state is HealthState.HEALTHY else 503

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe health payload."""
        return {
            "state": self.state.value,
            "connected": self.connected,
            "subscription_healthy": self.subscription_healthy,
            "buffer_available": self.buffer_available,
            "model_selected": self.model_selected,
            "detail": self.detail,
        }


@dataclasses.dataclass(frozen=True, slots=True)
class OutboundMessage:
    """One idempotent message produced from an OPC UA QualitySample."""

    message_id: str
    node_id: str
    value: Any
    quality: str
    status: str
    source_timestamp: str | None
    server_timestamp: str | None
    replayed: bool = False

    @classmethod
    def from_sample(cls, sample: QualitySample, *, replayed: bool = False) -> OutboundMessage:
        """Map one complete quality sample to a stable downstream envelope."""
        payload = sample.as_dict()
        canonical = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)
        message_id = hashlib.sha256(canonical.encode()).hexdigest()
        return cls(
            message_id=message_id,
            node_id=payload["node_id"],
            value=payload["value"],
            quality=payload["quality"],
            status=payload["status"],
            source_timestamp=payload["source_timestamp"],
            server_timestamp=payload["server_timestamp"],
            replayed=replayed,
        )

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe envelope. Consumers may use message_id for deduplication."""
        return {
            "message_id": self.message_id,
            "node_id": self.node_id,
            "value": self.value,
            "quality": self.quality,
            "status": self.status,
            "source_timestamp": self.source_timestamp,
            "server_timestamp": self.server_timestamp,
            "replayed": self.replayed,
        }


class OutboundGate:
    """Bounded admission to any outward transport; never blocks the OPC UA receive loop."""

    def __init__(self, capacity: int) -> None:
        if capacity < 1:
            raise ValueError("capacity must be at least one")
        self._capacity = capacity
        self._pending: list[OutboundMessage] = []

    @property
    def pending(self) -> int:
        """Messages admitted but not yet accepted by the transport."""
        return len(self._pending)

    def offer(self, message: OutboundMessage) -> bool:
        """Admit one message or return False without silently evicting old data."""
        if len(self._pending) >= self._capacity:
            return False
        self._pending.append(message)
        return True

    def drain(self, limit: int | None = None) -> tuple[OutboundMessage, ...]:
        """Remove at most limit messages in FIFO order for a transport batch."""
        count = self.pending if limit is None else max(0, min(limit, self.pending))
        result = tuple(self._pending[:count])
        del self._pending[:count]
        return result


def utc_iso(value: datetime | None) -> str | None:
    """Small transport helper to avoid naive datetime formatting in adapters."""
    return value.isoformat() if value else None


__all__ = [
    "GatewayHealth",
    "HealthState",
    "OutboundGate",
    "OutboundMessage",
]
