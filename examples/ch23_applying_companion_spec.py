"""Chapter 23: author a traceable companion profile over a client session.

Modes: owned-server
Learning goal: Author only complete companion requirements and verify the server read-back.
Invocation: uv run python examples/ch23_applying_companion_spec.py
"""

from __future__ import annotations

import asyncio

from _support import bullet, heading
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


async def run() -> None:
    """Build a model from evidence, author it, and check the returned server reports."""
    requirements = (
        CompanionRequirement(
            "CompanionMachineType",
            "SetPoint",
            RequirementLevel.MANDATORY,
            ComponentKind.COMPONENT,
            "Float",
            source="tutorial companion profile table 1, shall",
        ),
        CompanionRequirement(
            "CompanionMachineType",
            "VendorNote",
            RequirementLevel.OPTIONAL,
            ComponentKind.PROPERTY,
            "String",
            source="tutorial companion profile table 2, may",
        ),
    )
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        settings = ClientSettings(endpoint_url=server.endpoint, username="admin", password="admin")
        async with settings.create_client() as client:
            model = build_companion_model("tutorial companion", requirements)
            reports = await AddressSpaceAuthor(client, namespace_index=2).author_model(model.types)
            verification = check_companion_profile("tutorial companion", requirements, reports)
            heading("1. Every authored declaration has one profile source")
            bullet(str(model.as_dict()))
            heading("2. Verify what the server returned, not what the request contained")
            bullet(verification.summary_line())
            for finding in verification.findings:
                bullet(f"{finding.requirement.browse_name}: {finding.reason}")
    finally:
        await server.stop()


if __name__ == "__main__":
    asyncio.run(run())
