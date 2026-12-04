# Capstone - the assembled OPC UA edge gateway

*Status: runnable bounded capstone · example: `examples/capstone_edge_gateway.py` · integration:
`tests/integration/test_gateway_runner.py`*

## 1. Why this matters

The previous chapters prove individual building blocks. This capstone proves their assembly: one
configuration file selects endpoints, resolves configured paths, reads model coverage, creates a
subscription, buffers ordered notifications, starts supervision and shuts down in reverse order.

```console
uv run python examples/capstone_edge_gateway.py --demo --duration 2
```

## 2. What is assembled

| Chapter concern | Component used |
| --- | --- |
| connection/settings | `ClientSettings`, `EndpointDiscovery` |
| configuration decision | `ResolvedConfig`, `check_server` |
| model evidence | `AddressSpaceReader.coverage` |
| monitored values | `SubscriptionManager` |
| backpressure/loss record | `NotificationBuffer` |
| live supervision | `ConnectionSupervisor` |
| readiness and audit | `EdgeGatewayState`, `GatewayRunReport` |

The report names resolved NodeIds, created monitored items, buffered notifications, last supervisor
state and every lifecycle transition. A connection alone is not reported as readiness.

## 3. Boundaries

`EdgeGateway.run_for()` intentionally provides a bounded tutorial process. It is not a web server,
systemd/container init program or broker adapter. No fake delivery is counted: buffered notifications
remain in the local buffer until a concrete sink drains them. REST, messaging, persistent replay and
secured certificate deployment remain Chapter 30/Part 7 adapter and deployment concerns.

## 4. Verify

Run the demo with UaExpert connected to the same server process, subscribe to Temperature/Pressure,
and compare the NodeIds and arrival behavior with the capstone report. The integration test proves:

- two configured monitored tags resolve without hardcoded namespace indexes;
- two monitored items are created;
- at least one real notification reaches the application buffer;
- the supervisor reports a real health classification;
- lifecycle reaches `stopped` after every run.

## 5. Common mistakes and exercise

Do not mark the gateway healthy at `CONNECTED`, do not discard `QualitySample` status during outward
conversion, and do not treat a started buffer as a durable sink.

**Exercise:** Set the duration to zero and inspect the lifecycle. Then use a larger duration and
fill or drain the buffer. Success means configuration, subscription, health and delivery remain
separate observations and the process still shuts down cleanly.

## 6. What's next

A production capstone adapter would add a concrete REST/queue sink with acknowledgements, persistent
spool replay and secured/container deployment. Those additions consume the same runner and do not
replace its lifecycle evidence.
