"""Chapter 22 checks a written profile against the live authored model."""

from asyncua import ua

from opcua_toolkit import (
    AddressSpaceReader,
    CompanionRequirement,
    ComponentKind,
    DemoServer,
    DemoServerConfig,
    RequirementLevel,
    check_companion_profile,
)


async def test_live_profile_distinguishes_present_and_optional_claims(connect) -> None:
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        client = await connect(server.endpoint)
        pump = await AddressSpaceReader(client).read_type(ua.NodeId("PumpType", 2))
        result = check_companion_profile(
            "tutorial-pump-profile",
            (
                CompanionRequirement(
                    "PumpType",
                    "Pressure",
                    RequirementLevel.MANDATORY,
                    ComponentKind.COMPONENT,
                    "Double",
                    source="profile table A.1",
                ),
                CompanionRequirement(
                    "PumpType",
                    "VendorDiagnostics",
                    RequirementLevel.OPTIONAL,
                    source="profile table A.2",
                ),
            ),
            (pump,),
        )
        assert result.compliant
        assert result.findings[0].present
        assert not result.findings[1].present
    finally:
        await server.stop()
