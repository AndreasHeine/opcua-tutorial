"""Chapter 29 integration fault: delete a live subscription from the server side."""

from asyncua import ua

from opcua_toolkit import FaultKind, FaultSpec, SubscriptionManager, inject_fault


async def test_supervision_fault_has_machine_readable_evidence(demo_server, client) -> None:
    manager = SubscriptionManager(client, publishing_interval=100)
    await manager.start()
    await manager.subscribe([demo_server.tag_id("Temperature")], key="temperature")
    subscription_id = manager.subscription_id
    assert subscription_id is not None
    await demo_server.drop_subscription(subscription_id)

    async def operation() -> None:
        node = client.get_node(ua.NodeId(ua.ObjectIds.Server_ServiceLevel, 0))
        await node.read_value()

    evidence = await inject_fault(
        FaultSpec(FaultKind.REPLAY), operation, name="subscription deleted before read"
    )
    assert evidence.passed
    assert evidence.outcome == "returned"
    await manager.stop()
