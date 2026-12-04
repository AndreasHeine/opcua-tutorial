"""Chapter 18: server callbacks and owned runtime node management."""

import pytest
from asyncua import ua

from opcua_toolkit import RuntimeNodeManager, RuntimeNodeSpec, ServerMethodRegistry


async def test_registry_binds_behaviour_and_records_calls(demo_server, client) -> None:
    server = demo_server._require_server()
    registry = ServerMethodRegistry(server)
    await registry.bind(demo_server.method_id("AddValues"), lambda _parent, a, b: int(a) * int(b))

    parent = client.get_node(demo_server.line_node_id)
    result = await parent.call_method(demo_server.method_id("AddValues"), 6, 7)
    assert result == 42
    observations = registry.observations()
    assert len(observations) == 1
    assert observations[0].input_count == 2
    assert observations[0].ok


async def test_registry_refuses_a_non_method(demo_server) -> None:
    registry = ServerMethodRegistry(demo_server._require_server())
    with pytest.raises(TypeError, match="not a Method"):
        await registry.bind(demo_server.tag_id("Temperature"), lambda _parent: True)


async def test_runtime_manager_reuses_and_deletes_only_owned_children(demo_server) -> None:
    server = demo_server._require_server()
    parent = server.get_node(demo_server._nodes["line"].nodeid)
    manager = RuntimeNodeManager(parent, namespace_index=2)
    spec = RuntimeNodeSpec("TemporaryCommand", ua.VariantType.Int32, 1, writable=True)

    first = await manager.ensure_variable(spec)
    second = await manager.ensure_variable(spec)
    assert first.nodeid == second.nodeid
    assert manager.owned_names() == ("TemporaryCommand",)

    assert await manager.delete("TemporaryCommand")
    assert not await manager.delete("TemporaryCommand")
    assert manager.owned_names() == ()
