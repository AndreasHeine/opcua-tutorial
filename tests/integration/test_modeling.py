"""Bonus chapter: apply modelling recommendations to a live server type."""

from asyncua import ua

from opcua_toolkit import AddressSpaceReader, review_browse_name


async def test_live_type_names_are_reviewable(demo_server, connect) -> None:
    client = await connect(demo_server.endpoint)
    reader = AddressSpaceReader(client)
    report = await reader.read_type(ua.NodeId(ua.ObjectIds.BaseObjectType, 0))
    assert report.browse_name == "BaseObjectType"
    assert review_browse_name(report.browse_name, kind="object_type") == ()
