"""Chapter 19: event monitoring is a different subscription path from data changes.

Run:

    uv run python examples/ch19_events.py

Modes: owned-server
Learning goal: Receive an event through an explicit EventFilter and SelectClause.
Invocation: uv run python examples/ch19_events.py
"""

from __future__ import annotations

import asyncio

from _support import bullet, heading
from opcua_toolkit import (
    ClientSettings,
    DemoEventSource,
    DemoServer,
    DemoServerConfig,
    EventSubscriber,
)


async def run() -> None:
    """Emit a custom event from the server and select it from another client session."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        source = DemoEventSource(server.server_instance, server.line_node)
        await source.start(namespace_index=2)
        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            selected = ["EventType", "SourceName", "Severity", "Message", "Line"]
            pending = asyncio.create_task(
                EventSubscriber(client).next_event(server.line_node_id, selected)
            )
            await asyncio.sleep(0.1)
            await source.emit(message="bearing hot", severity=600, line="Line1")
            event = await pending
            heading("1. EventFilter SelectClause decides the returned columns")
            bullet(f"selected: {selected}")
            bullet(str(event.as_dict()))
            heading("2. Severity is an event field, not DataValue quality")
            bullet(f"Severity={event.by_name('Severity')} Message={event.by_name('Message').Text}")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
