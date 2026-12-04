# Chapter 30 - Interfaces out

*Part 8 · status: built and tested · example: `examples/ch30_interfaces_out.py` · tests:
`tests/unit/test_interfaces.py`*

## 1. Keep OPC UA out of the HTTP/messaging adapter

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

Chapter 31 assembles these interfaces with the client, supervision, queue, model selection and
security components into the capstone architecture.
