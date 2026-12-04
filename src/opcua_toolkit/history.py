"""Data history reads and application-owned retention (Chapter 20)."""

from __future__ import annotations

import dataclasses
from collections import deque
from datetime import UTC, datetime
from typing import Any

from asyncua import Client, Node, ua

from opcua_toolkit.nodeids import NodeIdLike, to_nodeid
from opcua_toolkit.quality import QualitySample
from opcua_toolkit.values import unwrap


@dataclasses.dataclass(frozen=True, slots=True)
class HistorySample:
    """One DataValue returned by HistoryReadRaw."""

    node_id: ua.NodeId
    value: Any
    status: ua.StatusCode
    source_timestamp: datetime | None
    server_timestamp: datetime | None

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe historical point with quality intact."""
        return {
            "node_id": str(self.node_id),
            "value": self.value,
            "status": self.status.name,
            "status_code": self.status.value,
            "source_timestamp": _iso(self.source_timestamp),
            "server_timestamp": _iso(self.server_timestamp),
        }


class HistoryReader:
    """Read bounded raw history without converting DataValues to naked values."""

    def __init__(self, client: Client) -> None:
        self._client = client

    async def read_raw(
        self,
        node: NodeIdLike | Node,
        *,
        start: datetime | None = None,
        end: datetime | None = None,
        max_values: int = 1_000,
    ) -> tuple[HistorySample, ...]:
        """Read one node's raw data history in bounded reverse-friendly form."""
        if max_values < 1:
            raise ValueError("max_values must be at least one")
        node_id = node.nodeid if isinstance(node, Node) else to_nodeid(node)
        target = node if isinstance(node, Node) else self._client.get_node(node_id)
        values = await target.read_raw_history(start, end, numvalues=max_values)
        return tuple(
            HistorySample(
                node_id=node_id,
                value=unwrap(value.Value),
                status=value.StatusCode or ua.StatusCode(ua.StatusCodes.Good),
                source_timestamp=_utc_or_none(value.SourceTimestamp),
                server_timestamp=_utc_or_none(value.ServerTimestamp),
            )
            for value in values[:max_values]
        )


class SampleHistory:
    """Bounded application-owned sample history, per NodeId and in arrival order."""

    def __init__(self, *, max_per_node: int = 10_000) -> None:
        if max_per_node < 1:
            raise ValueError("max_per_node must be at least one")
        self._max_per_node = max_per_node
        self._samples: dict[str, deque[QualitySample]] = {}

    def append(self, sample: QualitySample) -> None:
        """Retain one complete quality sample, evicting only that node's oldest point."""
        key = str(sample.node_id)
        queue = self._samples.setdefault(key, deque(maxlen=self._max_per_node))
        queue.append(sample)

    def between(
        self,
        node: NodeIdLike,
        start: datetime | None = None,
        end: datetime | None = None,
    ) -> tuple[QualitySample, ...]:
        """Query by source time; values without a source timestamp are omitted."""
        start_utc = _utc_or_none(start)
        end_utc = _utc_or_none(end)
        values = self._samples.get(str(to_nodeid(node)), ())
        return tuple(
            sample
            for sample in values
            if sample.source_timestamp is not None
            and (start_utc is None or sample.source_timestamp >= start_utc)
            and (end_utc is None or sample.source_timestamp <= end_utc)
        )

    def count(self, node: NodeIdLike) -> int:
        """Number of retained samples for one node."""
        return len(self._samples.get(str(to_nodeid(node)), ()))


def _utc_or_none(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


__all__ = ["HistoryReader", "HistorySample", "SampleHistory"]
