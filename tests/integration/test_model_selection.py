"""Chapter 24 selection fed by live model/profile reports."""

from asyncua import ua

from opcua_toolkit import (
    AddressSpaceReader,
    CompanionRequirement,
    ComponentKind,
    DemoServer,
    DemoServerConfig,
    ModelCandidate,
    RequirementLevel,
    SelectionOutcome,
    analyze_type_overlap,
    check_companion_profile,
    select_model,
)


async def test_live_preferred_profile_wins_when_models_overlap_compatibly(connect) -> None:
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        client = await connect(server.endpoint)
        reader = AddressSpaceReader(client)
        pump = await reader.read_type(ua.NodeId("PumpType", 2))
        machine = await reader.read_type(ua.NodeId("MachineType", 2))
        profile = check_companion_profile(
            "pump",
            (
                CompanionRequirement(
                    "PumpType",
                    "Pressure",
                    RequirementLevel.MANDATORY,
                    ComponentKind.COMPONENT,
                    "Double",
                ),
            ),
            (pump,),
        )
        fallback = check_companion_profile(
            "machine",
            (
                CompanionRequirement(
                    "MachineType",
                    "Temperature",
                    RequirementLevel.MANDATORY,
                    ComponentKind.COMPONENT,
                    "Double",
                ),
            ),
            (machine,),
        )
        choice = select_model(
            (
                ModelCandidate("pump", profile),
                ModelCandidate("machine", fallback, vendor_extension=True),
            ),
            (analyze_type_overlap(machine, pump),),
        )
        assert choice.outcome is SelectionOutcome.PREFERRED
        assert choice.selected == "pump"
    finally:
        await server.stop()
