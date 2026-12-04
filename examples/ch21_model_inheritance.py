"""Chapter 21: compare inherited information models from the live address space.

Modes: owned-server
Learning goal: Compare expanded type inheritance and model overlap explicitly.
Invocation: uv run python examples/ch21_model_inheritance.py
"""

from __future__ import annotations

import asyncio

from asyncua import ua

from _support import bullet, heading
from opcua_toolkit import (
    AddressSpaceReader,
    ClientSettings,
    DemoServer,
    DemoServerConfig,
    analyze_type_overlap,
)


async def run() -> None:
    """Read two live types and print their declaration overlap."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False, authored_model=True))
    await server.start()
    try:
        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            reader = AddressSpaceReader(client)
            machine = await reader.read_type(ua.NodeId("MachineType", 2))
            pump = await reader.read_type(ua.NodeId("PumpType", 2))
            report = analyze_type_overlap(machine, pump)
            heading("1. Same BrowseName, compared as an address-space contract")
            bullet(report.summary_line())
            for row in report.overlaps:
                bullet(f"{row.name}: {row.kind.value} - {row.reason}")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
