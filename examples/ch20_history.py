"""Chapter 20: server history and a gateway-owned bounded historian.

Run:

    uv run python examples/ch20_history.py

Modes: owned-server
Learning goal: Distinguish server history from bounded application-owned observation history.
Invocation: uv run python examples/ch20_history.py
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

from _support import bullet, heading
from opcua_toolkit import (
    ClientSettings,
    DemoServer,
    DemoServerConfig,
    HistoryReader,
    QualityReader,
    SampleHistory,
)


async def run() -> None:
    """Write several DataValues, read server history, then retain client-side samples."""
    path = Path("chapter20-demo-history.db")
    await asyncio.to_thread(path.unlink, missing_ok=True)
    server = DemoServer(DemoServerConfig(port=0, simulate=False, historize=True, history_path=path))
    await server.start()
    try:
        for value in (22.0, 23.0, 24.0):
            await server.set_value("Temperature", value)
            await asyncio.sleep(0.02)
        async with ClientSettings(endpoint_url=server.endpoint).create_client() as client:
            node = server.tag_id("Temperature")
            heading("1. HistoryReadRaw preserves status and timestamps")
            points = await HistoryReader(client).read_raw(
                node, start=datetime.now(UTC) - timedelta(seconds=10), max_values=100
            )
            for point in points[-5:]:
                bullet(str(point.as_dict()))

            heading("2. An application-owned historian does not depend on the server")
            owned = SampleHistory(max_per_node=2)
            for _ in range(3):
                sample = (await QualityReader(client).read([node]))[0]
                owned.append(sample)
                await asyncio.sleep(0.01)
            bullet(f"retained {owned.count(node)} of 3 client-side samples")
            for sample in owned.between(node):
                bullet(sample.summary_line())
    finally:
        await server.stop()
        await asyncio.to_thread(path.unlink, missing_ok=True)


if __name__ == "__main__":
    asyncio.run(run())
