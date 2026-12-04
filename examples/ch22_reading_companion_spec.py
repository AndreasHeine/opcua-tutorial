"""Chapter 22: turn a companion specification into an explicit checkable profile.

Modes: owned-server
Learning goal: Classify normative, optional, conditional and informative profile claims.
Invocation: uv run python examples/ch22_reading_companion_spec.py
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
    RequirementLevel,
    check_companion_profile,
)


async def run() -> None:
    """Read the server and compare it to a small illustrative companion profile."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        requirements = (
            CompanionRequirement(
                "PumpType",
                "Pressure",
                RequirementLevel.MANDATORY,
                ComponentKind.COMPONENT,
                "Double",
                source="illustrative profile table A.1 (shall)",
            ),
            CompanionRequirement(
                "PumpType",
                "MaintenanceNote",
                RequirementLevel.OPTIONAL,
                ComponentKind.PROPERTY,
                "String",
                source="illustrative profile table A.2 (may)",
            ),
        )
        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            pump = await AddressSpaceReader(client).read_type(ua.NodeId("PumpType", 2))
            report = check_companion_profile("Pump profile", requirements, (pump,))
            heading("1. Text becomes evidence, not a guessed server requirement")
            bullet(report.summary_line())
            for finding in report.findings:
                bullet(
                    f"{finding.requirement.level.value} {finding.requirement.browse_name}: "
                    f"present={finding.present}, compliant={finding.compliant} - {finding.reason}"
                )
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
