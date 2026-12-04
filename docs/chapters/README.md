# Chapters

All 31 chapter pages now exist. Chapters 1–3 establish the mental model and repository
rules; Chapters 4–31 contain runnable programs and tests against the live demo server. The bounded
assembly is documented in [capstone_edge_gateway.md](capstone_edge_gateway.md), while a production
daemon and concrete outward adapters remain roadmap deployment work.

Every chapter follows the same learning contract. Numbered examples also carry machine-readable
`Modes:`, `Learning goal:` and `Invocation:` fields in their module docstring; the unit suite refuses
an example that hides how it is meant to run:

1. **Why this matters** - the production problem and the decision the chapter teaches.
2. **OPC UA theory** - the service, model or protocol fact independently of this repository.
3. **Implementation** - the toolkit block, the measured example output and its limits.
4. **Verification** - the commands, tests and checks for a second client such as UaExpert or Prosys.
5. **Common mistakes** - the failure mode and the observable symptom.
6. **What's next** - the exact building block reused by the next chapter.

The later chapter pages may use shorter section titles, but they are reviewed against this
six-part contract. They explicitly describe chapters that do not talk to OPC UA directly, such
as deployment review, logging, outward interfaces and lifecycle architecture.

| Chapter | Title | Part | Example |
| --- | --- | --- | --- |
| [01](ch01_what_opcua_actually_is.md) | What OPC UA actually is | 1 | - |
| [02](ch02_nodes_references_namespaces.md) | Nodes, references and namespaces | 1 | - |
| [03](ch03_how_to_read_this_repository.md) | How to read this repository | 1 | - |
| [04](ch04_first_connection.md) | The first connection | 2 | `examples/ch04_first_connection.py` |
| [05](ch05_browsing.md) | Browsing | 2 | `examples/ch05_browsing.py` |
| [06](ch06_node_metadata.md) | Node metadata | 2 | `examples/ch06_node_metadata.py` |
| [07](ch07_bulk_read.md) | Reading values | 2 | `examples/ch07_bulk_read.py` |
| [08](ch08_bulk_write.md) | Writing values | 2 | `examples/ch08_bulk_write.py` |
| [09](ch09_methods.md) | Methods | 2 | `examples/ch09_methods.py` |
| [10](ch10_subscriptions.md) | Subscriptions | 3 | `examples/ch10_subscriptions.py` |
| [11](ch11_dispatch.md) | Dispatch | 3 | `examples/ch11_dispatch.py` |
| [12](ch12_supervision.md) | Supervision | 3 | `examples/ch12_supervision.py` |
| [13](ch13_discovery_driven_configuration.md) | Discovery-driven configuration | 4 | `examples/ch13_discovery.py` |
| [14](ch14_configuration.md) | Configuration that refuses mistakes | 4 | `examples/ch14_configuration.py` |
| [15](ch15_queues_and_buffering.md) | Queues and buffering | 4 | `examples/ch15_buffering.py` |
| [16](ch16_authored_address_space.md) | Author an address space | 5 | `examples/ch16_authored_address_space.py` |
| [17](ch17_data_quality_and_timestamps.md) | Data quality and timestamps | 5 | `examples/ch17_data_quality.py` |
| [18](ch18_methods_and_node_management.md) | Methods and node management | 5 | `examples/ch18_methods_and_node_management.py` |
| [19](ch19_events.md) | Events | 5 | `examples/ch19_events.py` |
| [20](ch20_history.md) | History | 5 | `examples/ch20_history.py` |
| [21](ch21_information_model_inheritance.md) | Information model inheritance | 6 | `examples/ch21_model_inheritance.py` |
| [22](ch22_reading_companion_spec.md) | Reading a companion specification | 6 | `examples/ch22_reading_companion_spec.py` |
| [23](ch23_applying_companion_spec.md) | Applying a companion specification | 6 | `examples/ch23_applying_companion_spec.py` |
| [24](ch24_multiple_models.md) | Two models in one server | 6 | `examples/ch24_multiple_models.py` |
| [25](ch25_policies_certificates_trust.md) | Policies, certificates and trust | 7 | `examples/ch25_security_certificates.py` |
| [26](ch26_users_roles_permissions.md) | Users, roles and permissions | 7 | `examples/ch26_users_roles_permissions.py` |
| [27](ch27_deployment.md) | Deployment | 7 | `examples/ch27_deployment.py` |
| [28](ch28_logging_diagnostics.md) | Logging and diagnostics | 8 | `examples/ch28_logging_diagnostics.py` |
| [29](ch29_testing.md) | Testing | 8 | `examples/ch29_testing_fault_injection.py` |
| [30](ch30_interfaces_out.md) | Interfaces out | 8 | `examples/ch30_interfaces_out.py` |
| [31](ch31_architecture.md) | Architecture | 8 | `examples/ch31_architecture.py` |
| [Bonus](bonus_modeling_best_practices.md) | OPC UA Modelling Best Practices | cross-cutting | `examples/bonus_modeling_best_practices.py` |

## Running any built chapter

```powershell
uv run python examples/ch10_subscriptions.py --demo
uv run python examples/ch10_subscriptions.py --demo --demo-port 48401
uv run python examples/ch10_subscriptions.py --endpoint opc.tcp://127.0.0.1:4840
```

Server-facing and deployment-focused examples may intentionally start an owned server or run an
offline review. Their chapter page states which steps cannot safely run against another plant.
All network claims retain a corresponding unit/integration test and a UaExpert/Prosys verification
step.
