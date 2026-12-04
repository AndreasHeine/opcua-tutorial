"""Chapter 21 reads inherited server models before comparing overlap."""

from asyncua import ua

from opcua_toolkit import AddressSpaceReader, DemoServer, DemoServerConfig, analyze_type_overlap


async def test_live_type_inheritance_is_the_input_to_overlap_analysis(connect) -> None:
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        client = await connect(server.endpoint)
        reader = AddressSpaceReader(client)
        machine = await reader.read_type(ua.NodeId("MachineType", 2))
        pump = await reader.read_type(ua.NodeId("PumpType", 2))
        report = analyze_type_overlap(machine, pump)
        by_name = {item.name: item for item in report.overlaps}
        assert report.compatible
        assert by_name["Temperature"].kind.value == "identical"
        assert by_name["Pressure"].kind.value == "unique"
        assert any(declaration.inherited_from == "MachineType" for declaration in pump.declarations)
    finally:
        await server.stop()
