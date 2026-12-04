"""Chapter 18: attach behaviour and manage nodes inside the server process.

The client-facing Method catalog from Chapter 9 and Method declarations from Chapter 16 are
unchanged. This example shows what only the server owner can do: replace a callback and create or
delete runtime nodes underneath a bounded owner.

Run with the tutorial server in-process:

    uv run python examples/ch18_methods_and_node_management.py

Modes: owned-server
Learning goal: Separate Method declaration, server callback and runtime node ownership.
Invocation: uv run python examples/ch18_methods_and_node_management.py
"""

from __future__ import annotations

import asyncio

from asyncua import ua

from _support import bullet, heading
from opcua_toolkit import (
    DemoServer,
    DemoServerConfig,
    MethodCatalog,
    MethodInvoker,
    RuntimeNodeManager,
    RuntimeNodeSpec,
    ServerMethodRegistry,
)


async def run() -> None:
    """Bind a callback, call it through a separate client, then manage a runtime Variable."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        raw = server.server_instance
        registry = ServerMethodRegistry(raw)
        await registry.bind(
            server.method_id("AddValues"), lambda _parent, first, second: int(first) * int(second)
        )

        from opcua_toolkit import ClientSettings  # noqa: PLC0415 - context scope is explicit

        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            heading("1. A declaration becomes behaviour only after callback binding")
            invoker = MethodInvoker(client)
            descriptors = await MethodCatalog(client).discover(server.line_node_id)
            descriptor = next(item for item in descriptors if item.browse_name == "AddValues")
            result = await invoker.call(
                descriptor,
                arguments={"First": 6, "Second": 7},
            )
            bullet(f"AddValues(6, 7) -> {result.output_of('Sum')} ({result.status.name})")
            bullet(str(registry.observations()[-1].as_dict()))

        heading("2. Runtime nodes are idempotent and deleted only by their owner")
        parent = raw.get_node(server.line_node_id)
        manager = RuntimeNodeManager(parent, namespace_index=2)
        spec = RuntimeNodeSpec("TemporaryBatch", ua.VariantType.String, "B-18", writable=True)
        first = await manager.ensure_variable(spec)
        second = await manager.ensure_variable(spec)
        bullet(f"ensure twice -> same NodeId: {first.nodeid == second.nodeid}")
        bullet(f"owned names: {manager.owned_names()}")
        bullet(f"delete owned node: {await manager.delete(spec.name)}")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
