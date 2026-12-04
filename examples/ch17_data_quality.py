"""Chapter 17: read value, quality and both timestamps as one fact.

Run against the tutorial server (which injects controlled DataValues from its own side):

    uv run python examples/ch17_data_quality.py --demo

Or read an existing node without changing its value:

    uv run python examples/ch17_data_quality.py \
        --endpoint opc.tcp://localhost:4840 --node ns=2;s=Temperature

Modes: demo, endpoint
Learning goal: Keep Value, StatusCode and both timestamps as one measurement.
Invocation: uv run python examples/ch17_data_quality.py --demo
"""

from __future__ import annotations

import argparse
import asyncio
from datetime import UTC, datetime, timedelta

from asyncua import ua

from _support import bullet, heading
from opcua_toolkit import ClientSettings, DemoServer, DemoServerConfig, QualityReader
from opcua_toolkit.nodeids import to_nodeid


async def run_demo() -> None:
    """Inject three quality states and read them through a second client."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        now = datetime.now(UTC)
        states = (
            ("Temperature", ua.StatusCodes.Good, now - timedelta(seconds=1)),
            ("Pressure", ua.StatusCodes.UncertainLastUsableValue, now - timedelta(seconds=5)),
            ("Vibration", ua.StatusCodes.BadSensorFailure, now - timedelta(minutes=2)),
        )
        for name, status, source in states:
            await server.set_data_value(
                name,
                ua.DataValue(
                    ua.Variant(await server.read_value(name)),
                    StatusCode=ua.StatusCode(status),
                    SourceTimestamp=source,
                    ServerTimestamp=now,
                ),
            )
        await show(server.endpoint, [server.tag_id(name) for name, _status, _source in states])
    finally:
        await server.stop()


async def show(endpoint: str, node_ids: list[ua.NodeId]) -> None:
    """Read and print complete quality samples from a live session."""
    async with ClientSettings(endpoint_url=endpoint).create_client() as client:
        samples = await QualityReader(client).read(node_ids, stale_after_seconds=30)
        heading("1. StatusCode is quality; a Good number is not the whole result")
        for sample in samples:
            bullet(sample.summary_line())
        heading("2. Source time is freshness; server time is receipt/processing time")
        for sample in samples:
            if sample.source_age_seconds is None or sample.server_age_seconds is None:
                bullet(f"{sample.node_id} timestamp missing")
                continue
            bullet(
                f"{sample.node_id} source-age={sample.source_age_seconds:.3f}s "
                f"server-age={sample.server_age_seconds:.3f}s stale={sample.stale}"
            )


def main() -> None:
    """Select the tutorial server or a read-only external endpoint."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--endpoint")
    parser.add_argument("--node", action="append", default=[])
    args = parser.parse_args()
    if args.demo:
        asyncio.run(run_demo())
    elif args.endpoint and args.node:
        asyncio.run(show(args.endpoint, [to_nodeid(node) for node in args.node]))
    else:
        parser.error("use --demo, or --endpoint with at least one --node")


if __name__ == "__main__":
    main()
