# Chapter 30 - Interfaces out

*Part 8 · status: built and tested · example: `examples/ch30_interfaces_out.py` · tests:
`tests/unit/test_interfaces.py`*

## 1. Keep OPC UA out of the HTTP/messaging adapter

**Learning goal:** Define transport-neutral health/data contracts and backpressure ownership before
choosing REST, messaging or another outward transport.

A web handler or message publisher should not own the OPC UA Client, subscription, reconnect loop
and spool. It receives transport-neutral models:

- `GatewayHealth` for liveness/readiness;
- `OutboundMessage` for one complete quality sample;
- `OutboundGate` for bounded FIFO admission before a particular transport is called.

This separation allows REST and messaging adapters to be restarted or tested without restarting
the OPC UA session. It also makes backpressure explicit: a full outbound gate returns `False`.
The caller decides whether Chapter 15's buffer/spool policy retains the data; the HTTP handler must
not block while waiting for the source session.

## 2. Health and data are different endpoints

`GatewayHealth` has an HTTP status hint and explicit connected/subscription/buffer/model fields.
A degraded health response should remain compact and safe. It should not dump certificates,
passwords, entire address spaces or raw exceptions.

`OutboundMessage` preserves value, quality, StatusCode, and both timestamps. Its SHA-256
`message_id` is derived from the complete sample, so a normal and replayed representation of the
same content are idempotently recognizable while `replayed` remains visible metadata.

```python
gate = OutboundGate(capacity=10_000)
if not gate.offer(OutboundMessage.from_sample(sample)):
    buffer_or_report_backpressure()
```

## 3. Run and verify

```console
uv run python examples/ch30_interfaces_out.py
```

The output is valid JSON payload material, but not a running HTTP server. That is intentional:
transport authentication, TLS, rate limits and deployment policy belong to the chosen adapter.
With a REST client or broker tool, verify that a replayed sample keeps the same `message_id`, that
Bad/Uncertain quality remains present, and that health returns non-2xx during degraded state.

## 4. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Blocking an HTTP request on the OPC UA receive loop | reconnect/subscription processing stalls | hand off through a bounded gate/queue |
| Treating health as a current value | a stale gateway reports healthy from an old sample | derive readiness from lifecycle and component state |
| Removing quality during JSON conversion | downstream treats Bad data as a valid number | export status/quality/timestamps and idempotency key |

**Exercise:** Fill the gate to capacity, offer one more message, then drain one and retry. Success
means loss/backpressure is explicit, FIFO is preserved and no silent eviction occurred.

## 5. Review boundary

This chapter provides adapter-neutral contracts, not a running REST or message-broker server.
Authentication, TLS, rate limiting and acknowledgement belong to the concrete adapter and are
part of the capstone integration work.

## 6. What's next

Chapter 31 assembles these interfaces with the client, supervision, queue, model selection and
security components into the gateway lifecycle contract.
