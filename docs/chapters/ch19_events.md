# Chapter 19 - Events

*Part 5 · status: built and tested · example: `examples/ch19_events.py` · tests:
`tests/unit/test_events.py`, `tests/integration/test_events.py`*

## 1. An event is not a data change

**Learning goal:** Build an event request as an ordered filter/select contract and keep event data
separate from Variable `DataValue` quality.

A monitored Variable sends a `DataChangeNotification`: one NodeId, its `DataValue` and the
ClientHandle. An event monitored item sends an `EventNotification`, selected through an
`EventFilter`. Event fields are ordered by the filter's SelectClause; there is no single `Value`
attribute to unwrap and no requirement that a Variable changed.

The filter is therefore part of the data contract. If a client requests `Message` and `Severity`,
it must label returned fields in that order. If it requests no fields, there is nothing useful to
interpret, so `EventSubscriber` refuses an empty select clause locally.

## 2. Server and client halves

`DemoEventSource` creates a custom `LineEventType` derived from `BaseEventType`, adds the custom
`Line` property and binds an asyncua `EventGenerator` to the emitting Object. `emit` fills the base
fields (`EventType`, `SourceNode`, `SourceName`, `Severity`, `Message`) and custom field before
triggering the notification.

`EventSubscriber.next_event` creates a subscription, an explicit EventFilter and an event
monitored item, then reads one notification from asyncua's ordered iterator. `EventRecord`
preserves field order and provides `by_name` mapping from the requested select clause.

```python
selected = ["EventType", "SourceName", "Severity", "Message", "Line"]
pending = EventSubscriber(client).next_event(line, selected)
await source.emit(message="bearing hot", severity=600, line="Line1")
event = await pending
```

## 3. Severity is not StatusCode quality

Chapter 17's `Good`/`Uncertain`/`Bad` is a DataValue StatusCode. BaseEvent Severity is a `UInt16`
from 1 (informational) to 1000 (maximum severity), with 0 not usually used for events. They answer
different questions and live in different notifications. Do not route an event into a quality
sample or a data-change buffer merely because both are time-stamped server notifications.

## 4. Run and verify

```console
uv run python examples/ch19_events.py
```

UaExpert or Prosys should subscribe to events on the `Line1` Object, select `EventType`,
`SourceName`, `Severity`, `Message` and `Line`, and observe the generated `LineEventType` event.
Changing the select clause should change the columns, not the event semantics.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Treating Event Severity as `StatusCode` | event severity is logged as Good/Bad quality | retain it as an event field |
| Assuming a fixed event payload | selected columns vary or arrive in another order | bind values to the SelectClause order |
| Routing events through the data-change buffer | event identity and queue semantics are lost | use an event-specific delivery path |

**Exercise:** Remove `Line` from the select clause, emit the same event, and verify that the server
returns fewer columns without changing the event itself. Then add `EventId` and `Time` and compare
receipt order by time rather than by arrival convenience.

## 6. What's next

Chapter 20 discusses event history separately from data history. Chapter 28 logs event arrival
and monitored-item metadata without claiming an event is a process value. Production gateways
should select only needed fields and bound event subscription queues just as Chapter 10 bounds
data-change queues.
