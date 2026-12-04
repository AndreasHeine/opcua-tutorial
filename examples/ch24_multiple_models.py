"""Chapter 24: select among companion and vendor models without browse-order guessing.

Modes: owned-server
Learning goal: Select or refuse models by an explicit priority and overlap policy.
Invocation: uv run python examples/ch24_multiple_models.py
"""

from __future__ import annotations

import asyncio

from asyncua import ua

from _support import bullet, heading
from opcua_toolkit import (
    AddressSpaceReader,
    ClientSettings,
    CompanionRequirement,
    ComponentKind,
    DemoServer,
    DemoServerConfig,
    ModelCandidate,
    RequirementLevel,
    analyze_type_overlap,
    check_companion_profile,
    select_model,
)


async def run() -> None:
    """Read a live companion/extension pair, verify profiles and select deterministically."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            reader = AddressSpaceReader(client)
            machine = await reader.read_type(ua.NodeId("MachineType", 2))
            pump = await reader.read_type(ua.NodeId("PumpType", 2))
            companion = check_companion_profile(
                "Pump companion",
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
            vendor = check_companion_profile(
                "Machine vendor fallback",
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
                    ModelCandidate("Pump companion", companion),
                    ModelCandidate("Machine fallback", vendor, vendor_extension=True),
                ),
                (analyze_type_overlap(machine, pump),),
            )
            heading("1. Priority, conformance and overlap are separate decisions")
            bullet(str(choice.as_dict()))
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
