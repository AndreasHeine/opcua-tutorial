"""Chapter 31 lifecycle driven by one real model discovery and subscription session."""

from asyncua import ua

from opcua_toolkit import AddressSpaceReader, EdgeGatewayState, GatewayPhase, SubscriptionManager


async def test_live_components_drive_gateway_state(demo_server, client) -> None:
    state = EdgeGatewayState()
    state.transition(GatewayPhase.STARTING, "connecting")
    state.transition(GatewayPhase.CONNECTED, "session active")

    reader = AddressSpaceReader(client)
    report = await reader.read_type(ua.NodeId(ua.ObjectIds.BaseObjectType, 0))
    assert report.browse_name == "BaseObjectType"
    state.mark_model_ready(report.browse_name)

    manager = SubscriptionManager(client, publishing_interval=100)
    await manager.start()
    await manager.subscribe([demo_server.tag_id("Temperature")], key="temperature")
    state.transition(GatewayPhase.SUBSCRIBING, "monitored item created")
    state.transition(GatewayPhase.RUNNING, "complete")
    assert state.health().connected
    assert state.health().subscription_healthy
    await manager.stop()
