"""Server event records and monitored-event subscriptions (Chapter 19).

Events are reported through EventNotifications and EventFilters, not through
the Variable data-change path. This module keeps the select-clause fields that
a client requested and avoids pretending an event is a value with a StatusCode.
"""

from __future__ import annotations

import contextlib
import dataclasses
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from asyncua import Client, Node, Server, ua

from opcua_toolkit.nodeids import NodeIdLike, to_nodeid


@dataclasses.dataclass(frozen=True, slots=True)
class EventRecord:
    """One EventNotification, reduced to fields selected by its filter."""

    event_type_id: ua.NodeId
    fields: tuple[Any, ...]
    names: tuple[str, ...]
    received_at: datetime | None = None

    def by_name(self, name: str, default: Any = None) -> Any:
        """Return one selected field by requested BrowseName."""
        for expected, value in zip(self.names, self.fields, strict=False):
            if expected == name:
                return value
        return default

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe mapping of selected fields."""
        return {
            "event_type": str(self.event_type_id),
            "received_at": self.received_at.isoformat() if self.received_at else None,
            **{
                name: _json_value(value)
                for name, value in zip(self.names, self.fields, strict=False)
            },
        }


class EventSubscriber:
    """Subscribe to EventNotifications with an explicit select clause."""

    def __init__(self, client: Client) -> None:
        self._client = client

    async def next_event(
        self,
        source: NodeIdLike | Node,
        select_names: Sequence[str],
        *,
        publishing_interval: float = 250.0,
        queue_size: int = 100,
    ) -> EventRecord:
        """Create one short-lived event monitored item and await the first event."""
        names = tuple(select_names)
        if not names or any(not name for name in names):
            raise ValueError("select_names must contain at least one non-empty field")
        node = source if isinstance(source, Node) else self._client.get_node(to_nodeid(source))
        event_filter = ua.EventFilter()
        for name in names:
            event_filter.SelectClauses.append(
                ua.SimpleAttributeOperand(
                    TypeDefinitionId=ua.NodeId(ua.ObjectIds.BaseEventType, 0),
                    BrowsePath=[ua.QualifiedName(name, 0)],
                    AttributeId=ua.AttributeIds.Value,
                )
            )
        subscription = await self._client.create_subscription(publishing_interval, None)
        try:
            await subscription.subscribe_events(node, evfilter=event_filter, queuesize=queue_size)
            notification = await subscription.next_event(timeout=5.0)
            if notification is None or notification.event is None:
                raise TimeoutError("no EventNotification arrived within 5 seconds")
            return EventRecord(
                event_type_id=notification.event.EventType,
                fields=tuple(
                    field.Value for field in (notification.event.event_fields or ())
                ),
                names=names,
                received_at=getattr(notification.event, "Time", datetime.now(UTC)),
            )
        finally:
            with contextlib.suppress(Exception):
                await subscription.delete()


class DemoEventSource:
    """Create a custom event type and generator owned by an asyncua server."""

    def __init__(self, server: Server, source: Node) -> None:
        self._server = server
        self._source = source
        self.event_type: Node | None = None
        self._generator: Any = None

    async def start(self, *, namespace_index: int) -> Node:
        """Create ``LineEventType`` and bind a generator to one emitting Object."""
        self.event_type = await self._server.create_custom_event_type(
            namespace_index,
            "LineEventType",
            ua.ObjectIds.BaseEventType,
            [("Line", ua.VariantType.String)],
        )
        self._generator = await self._server.get_event_generator(
            self.event_type, self._source.nodeid
        )
        return self._source

    async def emit(self, *, message: str, severity: int, line: str) -> None:
        """Trigger one event and fill BaseEvent plus custom fields."""
        if self._generator is None or self.event_type is None:
            raise RuntimeError("event source was not started")
        event = self._generator.event
        event.EventType = self.event_type.nodeid
        event.SourceNode = self._source.nodeid
        event.SourceName = str((await self._source.read_browse_name()).Name)
        event.Message = ua.LocalizedText(Text=message)
        event.Severity = severity
        event.Line = line
        await self._generator.trigger()



def _json_value(value: Any) -> Any:
    if isinstance(value, ua.LocalizedText):
        return value.Text
    if isinstance(value, ua.NodeId):
        return str(value)
    return value


__all__ = ["DemoEventSource", "EventRecord", "EventSubscriber"]
