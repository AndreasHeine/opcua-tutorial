"""Capstone: assemble the tutorial's real building blocks into a bounded edge gateway run."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from _support import bullet, heading
from opcua_toolkit import DemoServer, DemoServerConfig, load_gateway


async def run(config: Path, duration: float, *, demo: bool, endpoint: str | None) -> None:
    """Start the gateway against an explicit endpoint or an owned tutorial server."""
    server: DemoServer | None = None
    if demo:
        server = DemoServer(DemoServerConfig(port=0, simulate=True, simulation_interval=0.1))
        await server.start()
        endpoint = server.endpoint
    if endpoint is None:
        raise ValueError("pass --demo or --endpoint")
    try:
        gateway = await load_gateway(config, endpoint=endpoint)
        report = await gateway.run_for(duration)
        heading("1. One configuration drives the assembled gateway")
        bullet(json.dumps(report.as_dict(), indent=2, sort_keys=True))
        heading("2. The buffer reports exactly what the subscription produced")
        for line in gateway.buffer.describe():
            bullet(line)
    finally:
        if server is not None:
            await server.stop()


def main() -> None:
    """Run the capstone briefly so shutdown and evidence are part of the lesson."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--endpoint")
    parser.add_argument("--config", type=Path, default=Path(__file__).with_name("gateway.yaml"))
    parser.add_argument("--duration", type=float, default=2.0)
    args = parser.parse_args()
    asyncio.run(run(args.config, args.duration, demo=args.demo, endpoint=args.endpoint))


if __name__ == "__main__":
    main()
