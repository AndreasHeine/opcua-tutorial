"""Chapter 17 integration: status and timestamps survive a real OPC UA Read."""

from datetime import UTC, datetime, timedelta

import pytest
from asyncua import ua

from opcua_toolkit import DemoServer, QualityReader


@pytest.mark.parametrize(
    ("status", "quality"),
    [
        (ua.StatusCodes.Good, "good"),
        (ua.StatusCodes.UncertainLastUsableValue, "uncertain"),
        (ua.StatusCodes.BadSensorFailure, "bad"),
    ],
)
async def test_read_preserves_quality_and_both_timestamps(
    demo_server: DemoServer, client, status: int, quality: str
) -> None:
    source = datetime.now(UTC) - timedelta(seconds=20)
    server = datetime.now(UTC) - timedelta(seconds=10)
    await demo_server.set_data_value(
        "Temperature",
        ua.DataValue(
            ua.Variant(61.5, ua.VariantType.Double),
            StatusCode=ua.StatusCode(status),
            SourceTimestamp=source,
            ServerTimestamp=server,
        ),
    )

    node_id = demo_server.tag_id("Temperature")
    report = (await QualityReader(client).read([node_id], stale_after_seconds=30))[0]
    assert report.quality == quality
    assert report.value == (None if quality == "bad" else 61.5)
    assert report.status.value == status
    assert report.source_timestamp == source
    assert report.server_timestamp is not None
    assert abs((report.server_timestamp - report.observed_at).total_seconds()) < 1
    assert not report.stale


async def test_old_source_time_is_stale_even_when_status_is_good(
    demo_server: DemoServer, client
) -> None:
    now = datetime.now(UTC)
    await demo_server.set_data_value(
        "Pressure",
        ua.DataValue(
            ua.Variant(5.0, ua.VariantType.Double),
            StatusCode=ua.StatusCode(ua.StatusCodes.Good),
            SourceTimestamp=now - timedelta(minutes=5),
            ServerTimestamp=now,
        ),
    )

    report = (
        await QualityReader(client).read(
            [demo_server.tag_id("Pressure")], stale_after_seconds=30, observed_at=now
        )
    )[0]
    assert report.quality == "good"
    assert report.stale
    assert not report.as_dict()["usable"]
