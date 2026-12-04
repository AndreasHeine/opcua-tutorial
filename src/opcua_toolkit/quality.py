"""Interpret OPC UA DataValue quality and timestamps (Chapter 17).

A value is only one field of :class:`asyncua.ua.DataValue`. Its StatusCode tells
an application whether the value is usable, while SourceTimestamp and
ServerTimestamp answer two different questions: when the source produced it and
when the server observed it. This module turns those fields into an explicit,
JSON-safe sample without discarding the original OPC UA status bits.
"""

from __future__ import annotations

import dataclasses
import math
from datetime import UTC, datetime
from typing import Any

from asyncua import ua

from opcua_toolkit.errors import describe_status, format_node_id
from opcua_toolkit.nodeids import NodeIdLike, to_nodeid
from opcua_toolkit.values import unwrap


@dataclasses.dataclass(frozen=True, slots=True)
class QualitySample:
    """One value with quality, timestamps and age evaluated at read time."""

    node_id: ua.NodeId
    value: Any
    status: ua.StatusCode
    source_timestamp: datetime | None
    server_timestamp: datetime | None
    observed_at: datetime
    stale_after_seconds: float | None = None

    @property
    def usable(self) -> bool:
        """Good or Uncertain data is present; Bad data must not be published as current."""
        return not self.status.is_bad() and self.value is not None

    @property
    def quality(self) -> str:
        """Return the OPC UA severity band named by the StatusCode."""
        if self.status.is_bad():
            return "bad"
        if self.status.is_uncertain():
            return "uncertain"
        return "good"

    @property
    def source_age_seconds(self) -> float | None:
        """Age since the source timestamp, never inferred from arrival time."""
        return _age(self.observed_at, self.source_timestamp)

    @property
    def server_age_seconds(self) -> float | None:
        """Age since the server stamped the value."""
        return _age(self.observed_at, self.server_timestamp)

    @property
    def stale(self) -> bool:
        """Whether the source age exceeds the configured freshness boundary."""
        return bool(
            self.stale_after_seconds is not None
            and (
                self.source_timestamp is None
                or (self.source_age_seconds or 0.0) > self.stale_after_seconds
            )
        )

    def summary_line(self) -> str:
        """One reviewable line retaining the distinction between quality and value."""
        age = "unknown" if self.source_age_seconds is None else f"{self.source_age_seconds:.3f}s"
        freshness = " stale" if self.stale else ""
        return (
            f"{format_node_id(self.node_id)} {self.quality} "
            f"{describe_status(self.status)} value={self.value!r} source-age={age}{freshness}"
        )

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe representation suitable for Chapter 15 buffers and interfaces."""
        return {
            "node_id": format_node_id(self.node_id),
            "value": self.value,
            "quality": self.quality,
            "usable": self.usable and not self.stale,
            "status": self.status.name,
            "status_code": self.status.value,
            "source_timestamp": _iso(self.source_timestamp),
            "server_timestamp": _iso(self.server_timestamp),
            "observed_at": self.observed_at.isoformat(),
            "source_age_seconds": self.source_age_seconds,
            "server_age_seconds": self.server_age_seconds,
            "stale": self.stale,
        }


class QualityReader:
    """Read DataValues without collapsing status and timestamps into a Python value."""

    def __init__(self, client: Any) -> None:
        self._client = client

    async def read(
        self,
        nodes: list[NodeIdLike],
        *,
        stale_after_seconds: float | None = None,
        observed_at: datetime | None = None,
    ) -> tuple[QualitySample, ...]:
        """Read nodes in input order, preserving the server's complete DataValue."""
        if stale_after_seconds is not None and (
            not math.isfinite(stale_after_seconds) or stale_after_seconds <= 0
        ):
            raise ValueError("stale_after_seconds must be greater than zero")
        moment = _utc(observed_at or datetime.now(UTC))
        samples: list[QualitySample] = []
        for node_ref in nodes:
            node_id = to_nodeid(node_ref)
            value = await self._client.get_node(node_id).read_data_value(
                raise_on_bad_status=False
            )
            samples.append(
                QualitySample(
                    node_id=node_id,
                    value=unwrap(value.Value),
                    status=value.StatusCode or ua.StatusCode(ua.StatusCodes.Good),
                    source_timestamp=_utc_or_none(value.SourceTimestamp),
                    server_timestamp=_utc_or_none(value.ServerTimestamp),
                    observed_at=moment,
                    stale_after_seconds=stale_after_seconds,
                )
            )
        return tuple(samples)


def _utc(value: datetime) -> datetime:
    return value.replace(tzinfo=UTC) if value.tzinfo is None else value.astimezone(UTC)


def _utc_or_none(value: datetime | None) -> datetime | None:
    return None if value is None else _utc(value)


def _age(now: datetime, then: datetime | None) -> float | None:
    return None if then is None else max(0.0, (now - then).total_seconds())


def _iso(value: datetime | None) -> str | None:
    return value.isoformat() if value is not None else None


__all__ = ["QualityReader", "QualitySample"]
