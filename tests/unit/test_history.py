"""Chapter 20 retention and query rules."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from asyncua import ua

from opcua_toolkit import HistoryReader, QualitySample, SampleHistory

NODE = ua.NodeId("Temperature", 2)
NOW = datetime(2026, 1, 1, tzinfo=UTC)


def point(seconds: int) -> QualitySample:
    timestamp = NOW + timedelta(seconds=seconds)
    return QualitySample(NODE, seconds, ua.StatusCode(), timestamp, timestamp, timestamp)


def test_history_is_bounded_per_node() -> None:
    history = SampleHistory(max_per_node=2)
    for value in range(4):
        history.append(point(value))
    assert history.count(NODE) == 2
    assert [sample.value for sample in history.between(NODE)] == [2, 3]


def test_history_query_uses_source_time_and_inclusive_bounds() -> None:
    history = SampleHistory()
    for value in range(3):
        history.append(point(value))
    result = history.between(NODE, NOW + timedelta(seconds=1), NOW + timedelta(seconds=2))
    assert [sample.value for sample in result] == [1, 2]


def test_invalid_history_limits_are_refused() -> None:
    with pytest.raises(ValueError, match="at least one"):
        SampleHistory(max_per_node=0)
    reader = HistoryReader(object())
    with pytest.raises(ValueError, match="at least one"):
        asyncio.run(reader.read_raw(NODE, max_values=0))
