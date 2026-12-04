"""Chapter 19: EventNotifications traverse a real event monitored item."""

import asyncio

from opcua_toolkit import DemoEventSource, EventSubscriber


async def test_custom_event_round_trips_selected_fields(demo_server, client) -> None:
    source = DemoEventSource(demo_server.server_instance, demo_server.line_node)
    await source.start(namespace_index=2)

    pending = asyncio.create_task(
        EventSubscriber(client).next_event(
            demo_server.line_node_id,
            ["EventType", "SourceName", "Severity", "Message", "Line"],
        )
    )
    await asyncio.sleep(0.1)
    await source.emit(message="bearing hot", severity=600, line="Line1")
    report = await pending

    assert source.event_type is not None
    assert report.by_name("EventType") == source.event_type.nodeid
    assert report.by_name("SourceName") == "Line1"
    assert report.by_name("Severity") == 600
    assert report.by_name("Message").Text == "bearing hot"
    assert report.by_name("Line") == "Line1"
    assert report.received_at is not None
