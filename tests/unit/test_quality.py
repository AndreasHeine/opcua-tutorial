"""Chapter 17: quality and timestamps are fields, not logging decoration."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest
from asyncua import ua

from opcua_toolkit import QualityReader, QualitySample

NOW = datetime(2026, 1, 2, 12, 0, tzinfo=UTC)
NODE = ua.NodeId("Temperature", 2)


def sample(status: int = ua.StatusCodes.Good, **overrides: object) -> QualitySample:
    values: dict[str, object] = {
        "node_id": NODE,
        "value": 42.5,
        "status": ua.StatusCode(status),
        "source_timestamp": NOW - timedelta(seconds=2),
        "server_timestamp": NOW - timedelta(seconds=1),
        "observed_at": NOW,
    }
    values.update(overrides)
    return QualitySample(**values)  # type: ignore[arg-type]


def test_quality_keeps_good_and_uncertain_separate() -> None:
    assert sample().quality == "good"
    assert sample(ua.StatusCodes.UncertainLastUsableValue).quality == "uncertain"
    assert sample(ua.StatusCodes.UncertainLastUsableValue).usable
    assert sample(ua.StatusCodes.BadSensorFailure).quality == "bad"
    assert not sample(ua.StatusCodes.BadSensorFailure).usable


def test_source_and_server_clocks_answer_different_questions() -> None:
    report = sample()
    assert report.source_age_seconds == 2.0
    assert report.server_age_seconds == 1.0
    assert "Good (0x00000000)" in report.summary_line()


def test_staleness_is_a_policy_applied_to_source_time() -> None:
    report = sample(stale_after_seconds=1.5)
    assert report.stale
    assert not report.as_dict()["usable"]
    assert sample(stale_after_seconds=3).stale is False


def test_missing_source_timestamp_is_stale_when_freshness_is_required() -> None:
    assert sample(source_timestamp=None, stale_after_seconds=1).stale
    assert not sample(source_timestamp=None).stale


def test_status_code_is_not_lost_in_json() -> None:
    report = sample(ua.StatusCodes.BadSensorFailure)
    payload = report.as_dict()
    assert payload["status"] == "BadSensorFailure"
    assert payload["status_code"] == ua.StatusCodes.BadSensorFailure


@pytest.mark.parametrize("value", [0, -1, float("nan")])
def test_reader_refuses_invalid_stale_boundary(value: float) -> None:
    reader = QualityReader(object())
    with pytest.raises(ValueError, match="greater than zero"):
        asyncio.run(reader.read([NODE], stale_after_seconds=value))
