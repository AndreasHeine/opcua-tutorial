# Chapter 24 - Two models in one server

*Part 6 · status: built and tested · example: `examples/ch24_multiple_models.py` · tests:
`tests/unit/test_model_selection.py`, `tests/integration/test_model_selection.py`*

## 1. “It browsed fine” is not a selection policy

**Learning goal:** Select a companion/vendor model from an explicit, auditable priority and overlap
policy rather than from server browse order.

A server may expose a standard companion model, a newer profile and vendor extensions at the same
time. The browse order is not a preference declaration. `select_model` therefore requires an
ordered tuple of candidates and reviews them with explicit evidence:

1. detect overlap conflicts (Chapter 21);
2. take the first compliant profile (Chapter 22);
3. otherwise use the next compliant candidate, including a labelled vendor fallback;
4. otherwise refuse and expose every reviewed candidate.

A fallback does not mean “invent the missing companion fields from names that look similar”. The
chosen candidate is the contract the gateway will use, and its profile result remains attached to
the selection audit record.

## 2. Conflict policy

When the same BrowseName claims different NodeKind, DataType or ValueRank across the selected
models, the default is refusal. A caller may opt into a looser overlap policy only by explicitly
passing `refuse_conflicts=False`; that switch never makes the conflicting contracts compatible —
it only permits the application owner to accept the operational risk.

```python
selection = select_model(
    (
        ModelCandidate("companion", companion_report),
        ModelCandidate("vendor", vendor_report, vendor_extension=True),
    ),
    overlap_reports,
)
```

## 3. Run and verify

```console
uv run python examples/ch24_multiple_models.py
```

The demo `MachineType` and `PumpType` overlap compatibly through inheritance, so the preferred
Pump profile wins. In a second client, change one shared declaration's DataType or create a
same-name Vendor declaration. `select_model` must either receive a conflict report and refuse or
fail the relevant candidate's profile — it must not select based on whichever reference was
browsed first.

## 4. Common mistakes and learning exercise

**Common mistakes:** choosing the first conformant-looking BrowseName, combining fields from two
models without declaring the merge, or disabling conflict refusal without recording the owner of
that risk.

**Exercise:** Supply two compliant candidates with an overlap conflict, then run selection once
with the default and once with `refuse_conflicts=False`. Success means the first run refuses, the
second run is visibly an explicit policy override, and neither claims the models became compatible.

## 5. Review boundary

Part 7 now applies security around these model operations. A profile's conformance says nothing
about who may read, write or call the selected nodes.

## 6. What's next

Chapter 25 starts from the selected server identity and endpoint, then proves certificate policy and
ApplicationURI trust before the gateway uses its model or subscriptions.
