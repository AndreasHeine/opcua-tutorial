# Examples

One runnable script per built chapter. The output is part of the lesson; the unit and integration
suite is the proof. Chapters 1–3 are conceptual foundation chapters, so their primary artifact is
the corresponding chapter page.

| Part | Chapters | What the examples prove |
| --- | --- | --- |
| 2 | 4–9 | Connect, browse, inspect, read, write and call from the server's own answers |
| 3 | 10–12 | Subscription negotiation, ordered dispatch and supervision |
| 4 | 13–15 | Discovery-driven settings, validated configuration, buffering and spooling |
| 5 | 16–20 | Address-space authoring, quality, server methods, events and history |
| 6 | 21–24 | Inheritance, companion profiles, verified authoring and multi-model selection |
| 7 | 25–27 | Certificates/trust, identity/authorization and deployment topology |
| 8 | 28–31 | Diagnostics, fault evidence, outward interfaces and gateway lifecycle |

## Chapter index

| Chapter | Example | Core lesson |
| --- | --- | --- |
| 4 | `ch04_first_connection.py` | A connection reports a negotiated server answer |
| 5 | `ch05_browsing.py` | Find tags by reference-driven browsing |
| 6 | `ch06_node_metadata.py` | Published metadata is not enforcement |
| 7 | `ch07_bulk_read.py` | Reads are measurable, status-bearing batches |
| 8 | `ch08_bulk_write.py` | No exception is not a successful write |
| 9 | `ch09_methods.py` | Read a method declaration before calling it |
| 10 | `ch10_subscriptions.py` | Subscription parameters are negotiated |
| 11 | `ch11_dispatch.py` | One ordered consumer, many handlers |
| 12 | `ch12_supervision.py` | Silence has several different causes |
| 13 | `ch13_discovery.py` | Ask the server before configuring the client |
| 14 | `ch14_configuration.py`, `gateway.yaml` | Configuration refuses contradictions |
| 15 | `ch15_buffering.py` | Name ownership and loss at each queue |
| 16 | `ch16_authored_address_space.py` | Author and read back a server model |
| 17 | `ch17_data_quality.py` | Value, status and timestamps travel together |
| 18 | `ch18_methods_and_node_management.py` | Declarations become behaviour only inside the server owner |
| 19 | `ch19_events.py` | Event filters and select clauses define another notification path |
| 20 | `ch20_history.py` | Server history and application-owned retention are different |
| 21 | `ch21_model_inheritance.py` | Compare inherited semantic models explicitly |
| 22 | `ch22_reading_companion_spec.py` | Mandatory, optional and informative are different claims |
| 23 | `ch23_applying_companion_spec.py` | Author only evidence-complete profile requirements |
| 24 | `ch24_multiple_models.py` | Select or refuse models by policy, not browse order |
| 25 | `ch25_security_certificates.py` | Trust policy, mode, fingerprint and ApplicationURI together |
| 26 | `ch26_users_roles_permissions.py` | Identity, roles and AccessLevel are separate checks |
| 27 | `ch27_deployment.py` | Bind destination and advertised destination must both work |
| 28 | `ch28_logging_diagnostics.py` | Logs are structured, redacted interfaces |
| 29 | `ch29_testing_fault_injection.py` | Faults produce inspectable evidence |
| 30 | `ch30_interfaces_out.py` | Keep transport adapters outside the OPC UA session |
| 31 | `ch31_architecture.py` | Lifecycle phases make readiness explicit |
| Bonus | `bonus_modeling_best_practices.py` | Review naming and compatibility before publishing a model |

`gateway.yaml` remains the deployment starting point. `capstone_edge_gateway.py` now assembles the
core blocks in a bounded end-to-end run. It proves configuration, discovery, model evidence,
subscriptions, buffering, supervision and shutdown; a long-lived production daemon with concrete
REST/messaging delivery remains adapter/deployment work.

## Running network examples

Examples 4–16 use the common harness:

```powershell
uv run python examples/ch07_bulk_read.py --demo
uv run python examples/ch10_subscriptions.py --demo --demo-port 48401
uv run python examples/ch05_browsing.py --endpoint opc.tcp://127.0.0.1:4840
```

Examples 17–26 mix read-only client behavior, controlled server behavior and offline model
construction. Their own `--demo`/`--endpoint` or no-network usage is documented in each script and
chapter page. Server-mutating steps are never executed against an externally supplied plant unless
the user explicitly opts in.

## The shared harness

`_support.py` supplies the standard parser, `chapter_run`, demo lifecycle and print helpers for
chapters 4–16. Later examples use the same `ClientSettings`, `DemoServer`, heading and bullet
conventions; converting all remaining examples to `chapter_run` is part of the capstone
integration work.
