"""Chapter 26: live demo proves role enforcement is not AccessLevel."""

import pytest
from asyncua import ua

from opcua_toolkit import AddressSpaceAuthor, ClientSettings, ComponentSpec, ObjectTypeSpec


async def test_anonymous_can_read_a_node_but_cannot_manage_nodes(demo_server, client) -> None:
    assert await client.get_node(demo_server.tag_id("Temperature")).read_value() == 21.5
    author = AddressSpaceAuthor(client, namespace_index=2)
    with pytest.raises(Exception, match="BadUserAccessDenied"):
        await author.author_object_type(
            ObjectTypeSpec(
                name="AnonymousType",
                components=(ComponentSpec(name="Value", data_type="Double"),),
            )
        )


async def test_admin_identity_can_manage_nodes(demo_server) -> None:
    settings = ClientSettings(
        endpoint_url=demo_server.endpoint, username="admin", password="admin"
    )
    async with settings.create_client() as client:
        report = await AddressSpaceAuthor(client, namespace_index=2).author_object_type(
            ObjectTypeSpec(
                name="AdminType",
                components=(ComponentSpec(name="Value", data_type="Double"),),
            )
        )
        assert report.browse_name == "AdminType"


async def test_writable_value_is_governed_by_both_access_masks(demo_server, client) -> None:
    node = client.get_node(demo_server.tag_id("Setpoint"))
    access = await node.read_attribute(ua.AttributeIds.AccessLevel)
    user_access = await node.read_attribute(ua.AttributeIds.UserAccessLevel)
    assert int(access.Value.Value) & 2
    assert int(user_access.Value.Value) & 2
    await node.write_value(ua.Variant(70.0, ua.VariantType.Float))
    assert await node.read_value() == 70.0
