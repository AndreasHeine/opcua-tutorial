"""Chapter 26: authentication and role authorization are not AccessLevel.

Modes: owned-server
Learning goal: Separate authenticated identity, role capability and Variable access.
Invocation: uv run python examples/ch26_users_roles_permissions.py
"""

from __future__ import annotations

import asyncio

from _support import bullet, heading
from opcua_toolkit import (
    ENGINEER,
    OPERATOR,
    VIEWER,
    AddressSpaceAuthor,
    Capability,
    ComponentSpec,
    DemoServer,
    DemoServerConfig,
    Identity,
    ObjectTypeSpec,
    RoleAuthorizer,
)


async def run() -> None:
    """Show local role decisions and asyncua server-side enforcement."""
    auth = RoleAuthorizer((VIEWER, OPERATOR, ENGINEER))
    identities = (Identity("monitor", ("viewer",)), Identity("operator", ("operator",)))
    heading("1. Roles grant application capabilities explicitly")
    for identity in identities:
        for capability in (Capability.READ, Capability.WRITE, Capability.MANAGE_NODES):
            bullet(str(auth.authorize(identity, capability).as_dict()))

    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        heading("2. AccessLevel is not a session role")
        from opcua_toolkit import ClientSettings  # noqa: PLC0415 - explicit session contrast

        anonymous = ClientSettings(endpoint_url=server.endpoint)
        async with anonymous.create_client() as client:
            node = client.get_node(server.tag_id("Setpoint"))
            access = await node.get_access_level()
            bullet(f"Setpoint AccessLevel={sorted(level.name for level in access)}")
            try:
                await AddressSpaceAuthor(client, namespace_index=2).author_object_type(
                    ObjectTypeSpec(
                        name="DeniedType",
                        components=(ComponentSpec(name="Value", data_type="Double"),),
                    )
                )
            except Exception as exc:
                bullet(f"anonymous AddNodes denied: {exc.__class__.__name__}")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
