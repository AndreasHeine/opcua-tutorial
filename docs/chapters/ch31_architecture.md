# Chapter 31 - Edge gateway architecture

*Part 8 · status: built and tested · example: `examples/ch31_architecture.py` · tests:
`tests/unit/test_gateway.py`, `tests/integration/test_gateway.py`*

## 1. Assembly is a lifecycle

**Learning goal:** Express readiness as an ordered, auditable sequence of independently proven
components instead of inferring health from a connected client object.

The gateway is not “a Client with extras”. It has an explicit sequence:

1. validate configuration, security material and deployment endpoint;
2. establish and confirm the OPC UA session;
3. read/select the information model and companion profile;
4. create or restore subscriptions/monitored items;
5. become Running only when buffering and outward interfaces are ready;
6. enter Degraded without discarding model/subscription state;
7. stop consumers, supervisor, client and persistence in dependency order.

`EdgeGatewayState` enforces valid phase transitions and returns `GatewayHealth`, so an object that
exists is not falsely reported as ready. Every transition is timestamped and auditable.

## 2. Component boundaries

| Concern | Building block |
| --- | --- |
| endpoint/session | `ClientSettings`, discovery/security |
| address semantics | `AddressSpaceReader`, companion profile/model selection |
| live values | `QualityReader`, `SubscriptionManager`, supervisor |
| buffering/replay | `NotificationBuffer`, `JsonlSpool` |
| outward transport | `OutboundMessage`, `OutboundGate` |
| observability | structured diagnostics and lifecycle audit |
| fault evidence | Chapter 29 injection/evidence |

Components communicate through typed records. The outward interface never receives an OPC UA
session, and the authoring/server runtime modules are never started merely to read a vendor.

## 3. Restart policy

A restart rebuilds the same explicit phases. Before exposing healthy:

- verify endpoint and certificate policy again;
- rediscover/select the information model;
- recreate subscriptions and retain spool/buffer policy;
- reconcile sequence/timestamps; republishing may arrive behind newer data;
- publish a structured readiness transition.

```python
state = EdgeGatewayState()
state.transition(GatewayPhase.STARTING, "validated config")
state.transition(GatewayPhase.CONNECTED, "session active")
state.mark_model_ready(selected.name)
```

## 4. Run and verify

```console
uv run python examples/ch31_architecture.py
```

Verify the final health payload with UaExpert/Prosys serving as the independent OPC UA observer:
the selected type/profile and subscribed NodeIds must be reachable there, while gateway phase and
outward queue state remain application concerns. A deployment must prove session, model,
subscription and outward readiness separately rather than treating one successful connection as
all four.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Marking healthy immediately after connect | model/subscription/queue are not ready | use one phase per proven component |
| Replacing the lifecycle state during reconnect | history of degradation disappears | retain state and append transitions |
| Integrating components through global mutable objects | restart and shutdown order become implicit | inject typed records and own lifetimes |

**Exercise:** Introduce a degraded subscription and a full outbound gate. Update the lifecycle and
health projection separately, then define the exact condition that returns to Running. Success means
“connected” and “ready” cannot be confused.

## 6. What's next: the capstone

This completes the 31-chapter curriculum. The current example is a lifecycle contract, not the final
continuously running gateway. The capstone will instantiate and coordinate the existing client,
supervision, buffer/spool, model selection, outward interface and diagnostics blocks end to end.
