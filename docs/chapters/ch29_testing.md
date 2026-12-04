# Chapter 29 - Testing

*Part 8 · status: built and tested · example: `examples/ch29_testing_fault_injection.py` · tests:
`tests/unit/test_testing.py`, `tests/integration/test_testing.py`*

## 1. Three layers

**Learning goal:** Separate deterministic unit decisions, live protocol evidence and explicit fault
scenarios so a green test states exactly what was proved.

- **Unit tests** pin decisions: validation, chunking, selection, redaction, authorization policy.
- **Integration tests** use a real OPC UA client/server and prove service behavior, not just mocks.
- **Fault injection** creates disconnect, timeout, bad-status, delay and replay-shaped cases that a
  happy demo server never produces by accident.

`FaultSpec` names the intended fault and optional delay. `inject_fault` records elapsed time,
outcome and exception detail as `TestEvidence`. A test can assert the evidence and still attach
it to logs/CI artifacts; merely swallowing an exception does not prove recovery behavior.

## 2. Do not hide vendor behavior in a universal fake

The helper supplies timing and evidence. The test action still creates the specific fault in the
component under test: stop the server, delete a subscription, return a Bad StatusCode, delay a
sink, or enqueue a replayed sequence. This keeps the fake small and prevents a tutorial harness
from promising behavior its in-memory API never measures.

```python
evidence = await inject_fault(
    FaultSpec(FaultKind.DISCONNECT),
    action,
    name="reconnect after lost server",
    expected_exception=ConnectionError,
)
assert evidence.passed
```

## 3. Run and verify

```console
uv run python examples/ch29_testing_fault_injection.py
uv run pytest tests/unit -q
uv run pytest tests/integration -q
```

A second client/server (UaExpert or Prosys) can validate the integration fixtures' address-space
claims, while fault timing remains a programmatic test concern. The roadmap's completion gate is
not a single green example: lint, types, unit, integration and external-client verification all
remain separate evidence.

## 4. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| A mock matches only the happy path | production wire behavior diverges | keep one real integration test |
| A swallowed exception marks recovery | test passes without observing state | assert the expected evidence and final state |
| One flaky timing assertion | CI alternates between pass/fail | inject a declared schedule and report elapsed time |

**Exercise:** Run the same action with a delay, then a timeout, then a duplicate replay. Success means
the evidence identifies the exact fault, and the resulting state assertion proves recovery rather
than merely proving that no exception escaped.

## 5. Review boundary

`inject_fault` records schedules and outcomes; the test action still creates the real component
fault. The current example is intentionally small and does not replace a long-running restart test.

## 6. What's next

Chapter 30 exposes a compact subset of this evidence and gateway state through external interfaces
without embedding an OPC UA server inside the interface.
