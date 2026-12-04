"""Chapter 19 unit rules for event select-clause records."""

import asyncio
from datetime import UTC, datetime

import pytest
from asyncua import ua

from opcua_toolkit import EventRecord, EventSubscriber


def test_event_fields_are_named_by_the_select_clause() -> None:
    record = EventRecord(
        ua.NodeId(ua.ObjectIds.BaseEventType, 0),
        (500, ua.LocalizedText(Text="bearing hot")),
        ("Severity", "Message"),
        datetime(2026, 1, 1, tzinfo=UTC),
    )
    assert record.by_name("Severity") == 500
    assert record.as_dict()["Message"] == "bearing hot"


def test_empty_select_clause_is_refused_before_subscribe() -> None:
    subscriber = EventSubscriber(object())
    with pytest.raises(ValueError, match="at least one"):
        asyncio.run(subscriber.next_event(ua.NodeId(1, 0), []))
