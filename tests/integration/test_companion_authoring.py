"""Chapter 23 round trip: profile -> AddNodes -> independent profile check."""

from asyncua import ua

from opcua_toolkit import (
    AddressSpaceAuthor,
    ClientSettings,
    CompanionRequirement,
    ComponentKind,
    DemoServer,
    DemoServerConfig,
    RequirementLevel,
    build_companion_model,
    check_companion_profile,
)


async def test_verified_profile_can_be_authored_and_read_back() -> None:
    requirements = (
        CompanionRequirement(
            "CompanionMachineType",
            "SetPoint",
            RequirementLevel.MANDATORY,
            ComponentKind.COMPONENT,
            "Float",
            source="tutorial companion profile table 1 (shall)",
        ),
        CompanionRequirement(
            "CompanionMachineType",
            "VendorNote",
            RequirementLevel.OPTIONAL,
            ComponentKind.PROPERTY,
            "String",
            source="tutorial companion profile table 2 (may)",
        ),
    )
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        admin = ClientSettings(endpoint_url=server.endpoint, username="admin", password="admin")
        async with admin.create_client() as client:
            author = AddressSpaceAuthor(client, namespace_index=2)
            model = build_companion_model("tutorial companion", requirements)
            reports = await author.author_model(model.types)

            check_client = ClientSettings(endpoint_url=server.endpoint)
            async with check_client.create_client() as reader_client:
                final = check_companion_profile("tutorial companion", requirements, reports)
                assert final.compliant
                live_node = reader_client.get_node(ua.NodeId("CompanionMachineType", 2))
                live = await live_node.read_browse_name()
                assert live.Name == "CompanionMachineType"
    finally:
        await server.stop()
