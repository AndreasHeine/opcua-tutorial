# Chapter 17 - Data quality and timestamps

*Part 5 · status: built and tested · example: `examples/ch17_data_quality.py` · tests:
`tests/unit/test_quality.py`, `tests/integration/test_quality.py`*

## 1. Why a value is not the measurement

**Learning goal:** Keep a process measurement, its quality and its two clocks together, then make
freshness a separate application decision.

OPC UA reads a `DataValue`, not a naked Python number. The object carries a Value, a StatusCode,
a SourceTimestamp and a ServerTimestamp. Discarding all but the Value changes the measurement:

- `Good` means the value is valid;
- `Uncertain` means the last value may still be available, but it must not look as trustworthy as
  a normal `Good` sample;
- `Bad` means the value must not be exposed as current data even if a stale payload remains.

The two timestamps answer different questions. `SourceTimestamp` says when the source produced the
value. `ServerTimestamp` says when the server processed or supplied it. A fast server can receive an
old source value very recently; using the server time alone makes stale process data look fresh.

## 2. Quality policy belongs outside the read operation

`StatusCode` severity comes from OPC UA. Freshness is application policy. `QualityReader` therefore
does two separate things:

1. preserve the status and both timestamps as delivered by the server;
2. when the caller supplies `stale_after_seconds`, classify source age and expose `stale`.

A missing source timestamp is not guessed from server time. When a freshness requirement exists,
it is stale. Without a policy it remains “unknown”, because the toolkit does not invent a time.

```python
from opcua_toolkit import QualityReader

samples = await QualityReader(client).read(["ns=2;s=Temperature"], stale_after_seconds=30)
if samples[0].usable and not samples[0].stale:
    publish(samples[0].value)
```

`QualitySample.as_dict()` retains the severity name and numeric status bits, both timestamps,
observed time, ages and the combined usability verdict. This is suitable for the buffer and spool
building blocks from Chapter 15: downstream logic can inspect quality after transport delay.

## 3. Run it

```console
uv run python examples/ch17_data_quality.py --demo
```

The demo server deliberately publishes one Good, one Uncertain and one Bad `DataValue`. The Bad
sample may no longer contain a Variant on Read: asyncua suppresses the payload when the status is
Bad, and `QualityReader` reports the honest result (`value=None`, `quality=bad`).

The integration test also measures an implementation detail worth knowing: this demo server
preserves the supplied SourceTimestamp but stamps ServerTimestamp during the Read response. A
client that displays them as the same concept will be wrong even though both are valid OPC UA
fields.

## 4. Verify with a second client

Start the server and browse to `ProductionLine/Line1/Temperature` in UaExpert or Prosys. Enable
Value, StatusCode and both timestamps in the attribute view. Write a client-side comparison between
an old SourceTimestamp and the server response timestamp. The same node should show a current
server clock while retaining the source age.

The expected decision is independent of the UI: an Uncertain status remains distinct from Good,
and Bad is never publishable merely because a numeric value appeared in the past.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Publishing only `Value` | a Bad or Uncertain sample looks identical to current Good data | retain `status` and `quality` |
| Subtracting the server timestamp | old source data appears fresh | calculate freshness from `SourceTimestamp` |
| Inventing `SourceTimestamp` on missing data | clocks appear healthy without source evidence | keep it `None` and apply the configured policy |

**Exercise:** Change `stale_after_seconds` to 2 and decide, for each Good/Uncertain/Bad sample,
whether an operator UI, an event/log sink and a historian should keep it. Success means the three
decisions are explicit and none treats `Bad` as publishable current data.

## 6. What's next

- Chapter 18 attaches this `DataValue` policy to method-driven state changes.
- Chapter 19 carries event severity separately from Variable quality; they are not the same status.
- Chapter 20 stores the complete sample, including timestamps and status, in history.
- The capstone exports the JSON-safe representation instead of discarding quality at the edge.
