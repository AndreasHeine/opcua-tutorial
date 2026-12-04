"""Chapter 29: run a fault injection and print evidence, not a blind assertion.

Modes: offline
Learning goal: Record which fault was injected and which outcome the test actually observed.
Invocation: uv run python examples/ch29_testing_fault_injection.py
"""

from __future__ import annotations

import asyncio

from _support import bullet, heading
from opcua_toolkit import FaultKind, FaultSpec, inject_fault


async def run() -> None:
    """Inject one disconnect-shaped exception and retain it as evidence."""

    async def action() -> None:
        raise ConnectionError("demo server disappeared")

    evidence = await inject_fault(
        FaultSpec(FaultKind.DISCONNECT),
        action,
        name="gateway survives lost server",
        expected_exception=ConnectionError,
    )
    heading("1. The test records which fault was expected and what really happened")
    bullet(str(evidence.as_dict()))


if __name__ == "__main__":
    asyncio.run(run())
