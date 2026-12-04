"""Chapter 20 integration: raw history comes back as complete DataValues."""

import asyncio
from datetime import UTC, datetime, timedelta
from pathlib import Path

from asyncua import ua

from opcua_toolkit import DemoServer, DemoServerConfig, HistoryReader


async def test_server_history_returns_written_data_values(tmp_path: Path, connect) -> None:
    server = DemoServer(
        DemoServerConfig(
            port=0,
            simulate=False,
            historize=True,
            history_path=tmp_path / "chapter20.db",
        )
    )
    await server.start()
    try:
        client = await connect(server.endpoint)
        node = server.tag_id("Temperature")
        started = datetime.now(UTC) - timedelta(seconds=1)
        for value in (22.0, 23.0, 24.0):
            await server.set_data_value(
                "Temperature",
                ua.DataValue(
                    ua.Variant(value, ua.VariantType.Double),
                    StatusCode=ua.StatusCode(ua.StatusCodes.Good),
                    SourceTimestamp=datetime.now(UTC),
                ),
            )
            await asyncio.sleep(0.01)
        points = await HistoryReader(client).read_raw(node, start=started, max_values=10)
        values = [point.value for point in points]
        assert values[-3:] == [22.0, 23.0, 24.0]
        assert all(point.status.is_good() for point in points)
        assert all(point.source_timestamp is not None for point in points)
    finally:
        await server.stop()
