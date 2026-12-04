# Chapter 20 - History

*Part 5 · status: built and tested · example: `examples/ch20_history.py` · tests:
`tests/unit/test_history.py`, `tests/integration/test_history.py`*

## 1. Historization is a server contract

**Learning goal:** Distinguish a server's retained history contract from the samples an application
actually observed, and preserve quality/timestamps in both directions.

A node with `Historizing=True` is not necessarily a history service a client may query. The server
must expose `HistoryRead` and retain samples under its own policy. Retention count, deadband,
modified-data support, source order and continuation points are server decisions.

`HistoryReader.read_raw` deliberately bounds the request through `max_values`. It preserves every
`DataValue` StatusCode and both timestamps in `HistorySample`; turning history into a list of
numbers discards exactly the quality information Chapter 17 established. End users must check the
history result's time ordering and bounds rather than infer the policy from the current value.

## 2. The client-owned alternative

`SampleHistory` is not a replacement for HistoryRead. It is a bounded gateway-side store for
samples a client actually observed. Its purpose is survivability and explicit ownership:

- cap retention per NodeId;
- retain `QualitySample` including quality and clocks;
- query by SourceTimestamp;
- never claim to hold points the client did not receive while disconnected.

This distinction matters operationally. Server history may be more complete; gateway history may
survive a server replacement or vendor migration. Neither is proof that there was no gap without a
source or sequence audit.

```python
points = await HistoryReader(client).read_raw(node, start=start, max_values=1000)
owned = SampleHistory(max_per_node=10_000)
for sample in current_samples:
    owned.append(sample)
```

## 3. Run and verify

```console
uv run python examples/ch20_history.py
```

The demo starts its opt-in SQLite backend, historizes Temperature, writes three values, and reads
those complete points through `HistoryReadRaw`. It then appends current QualitySamples to a
per-node history capped at two, making eviction visible.

In UaExpert or Prosys, open History on the demo Temperature node, select a short interval, and
compare the same count and SourceTimestamp values. The capability shown by the server must be
verified with a HistoryRead request; `Historizing=True` alone is not enough.

## 4. Theory boundary

This chapter intentionally does not implement processed history aggregates, event history, or a
persistent gateway historian. Those have separate service contracts and storage requirements.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Treating `Historizing=True` as proof of query support | HistoryRead fails or returns policy-dependent gaps | execute HistoryRead and inspect results |
| Exporting only historical numbers | a Bad/Uncertain point becomes an apparently valid sample | retain status and timestamps |
| Claiming application history is complete | disconnect gaps are hidden | record only observations and expose the gap |

**Exercise:** Limit `SampleHistory` to two items, append four samples with different source times,
and query a subinterval. Success means eviction is visible, ordering follows source time, and the
application does not claim the evicted or unobserved values exist.

## 6. What's next

Part 6 applies these readers to companion information models. Later production chapters add
security, observability and interface durability around the same preserved samples.
