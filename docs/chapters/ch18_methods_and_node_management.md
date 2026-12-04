# Chapter 18 - Methods and node management on the server

*Part 5 · status: built and tested · example: `examples/ch18_methods_and_node_management.py` ·
tests: `tests/unit/test_server_runtime.py`, `tests/integration/test_server_runtime.py`*

## 1. A Method node is not a function

**Learning goal:** Separate a Method's address-space declaration, its server-owned implementation,
and a client's permission to call it.

Chapter 9 discovers and calls a Method through the client service. Chapter 16 authors the Method
node and its `InputArguments`/`OutputArguments`. Neither chapter executes Python. OPC UA separates
the address-space declaration from the implementation owned by the server process.

That separation is useful: a client can discover the signature even while the method is disabled,
and a commissioning client can create a declaration for an implementation that will be bound by a
different process. It is also why Method authoring through a remote client cannot attach an
`asyncio` callback. A Python callable is not an OPC UA address-space value.

## 2. Binding behaviour

`ServerMethodRegistry.bind` works only with an asyncua server's internal address space. It refuses a
non-Method node, registers one callback, sets `Executable`/`UserExecutable`, and records each call
with its parent Object, input count and callback outcome.

The callback receives ordinary Python values because asyncua's `uamethod` adapter unwraps OPC UA
Variants. `CallMethodResult` and `StatusCode` may be returned when the implementation needs to send
an OPC UA-level outcome; ordinary values are converted into output Variants by asyncua.

```python
registry = ServerMethodRegistry(server)
await registry.bind(add_values_node, lambda parent, a, b: a + b)
```

A client still uses Chapter 9's `MethodCatalog` and `MethodInvoker`. The callback binding is not a
client concern and changes neither the signature nor NodeId.

## 3. Runtime node ownership

A client `AddNodes` permission is not a reason for arbitrary code to delete whatever NodeId it is
given. `RuntimeNodeManager` is scoped to one parent node and tracks the runtime children it created
or explicitly adopted. `ensure_variable` is idempotent by child BrowseName; `delete` accepts a name
only from that ownership set.

The manager does not scan the entire address space and cannot delete a sibling merely because a
caller knows its NodeId. This is a small local rule, but it prevents a common server-side failure:
a component intended for one runtime feature deletes a node owned by another feature.

## 4. Run and verify

```console
uv run python examples/ch18_methods_and_node_management.py
```

The example rebinds the demo server's `AddValues` method, calls it through a real client, observes
the server callback record, creates a runtime Variable twice and proves the second operation
reuses the same NodeId before deletion.

For UaExpert or Prosys verification, start `opcua-tutorial-server` and connect to the server.
Confirm that each method's `Executable` and `UserExecutable` attributes are true and that the
`InputArguments`/`OutputArguments` signatures match the actual call. A runtime node that has been
deleted must no longer be browsable below its owning Object.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Setting `Executable=True` and treating that as permission | a user can discover the method but receives an authorization refusal | keep executability and session authorization separate |
| Registering callback behavior on the client process | the declaration exists, but Call returns no implementation | bind behavior only in the server owner |
| Deleting by an arbitrary NodeId | one runtime feature removes another feature's node | scope deletion to an owned parent/name set |

**Exercise:** Replace the callback with one that rejects a negative input and make the expected
OPC UA result observable to the caller. Success means a correct NodeId and argument list alone do
not hide a negative business outcome.

## 6. What's next

Events in Chapter 19 are emitted by the server process, but they are not Methods and do not return
Call results. History in Chapter 20 stores state transitions, including method-driven changes, but
it does not infer why a variable changed. Server security in Chapters 25-26 decides who may call a
method; `Executable=True` alone is not authorisation.
