# Chapter 27 - Deployment

*Part 7 · status: built and tested · example: `examples/ch27_deployment.py` · tests:
`tests/unit/test_deployment.py`, `tests/integration/test_deployment.py`*

## 1. Bind address and advertised address answer different questions

**Learning goal:** Review where the server listens, what URL it announces and which machine/network
boundary actually owns reachability.

The server binds a socket on `host:port`. It advertises endpoint URLs that clients must dial. In a
container or behind a proxy those values often differ:

- bind `0.0.0.0:4840` to accept forwarded traffic;
- advertise `opc.tcp://gateway.example:4840`, a DNS name reachable by clients;
- expose and firewall exactly the chosen host port;
- ensure the proxy/TCP path preserves the binary protocol and endpoint identity used in Chapter 25.

Advertising `0.0.0.0`, `::` or loopback is a client bug: a wildcard is a local bind instruction,
not a destination; loopback tells every remote client to contact itself.

`review_deployment` records errors for invalid schemes/ports, wildcard advertisements and container
loopback contradictions. Loopback used for local-only development is deployable with a warning,
not silently treated as a production endpoint.

## 2. Containers and proxies

A container process must normally bind a wildcard inside the container while publishing a fixed
external hostname and mapped port. A reverse proxy commonly creates the opposite upstream shape:
the OPC UA service binds loopback and only the proxy owns the external interface. Review proxy and
container modes explicitly; do not infer topology from a URL that happens to connect from the same
machine.

```console
uv run python examples/ch27_deployment.py \
  --container --bind-host 0.0.0.0 \
  --advertised-url opc.tcp://gateway.example.net:4840
```

## 3. Verify with a second client

Start the server on a non-loopback interface or inside a container, then connect from another
machine with UaExpert/Prosys using only the advertised endpoint. A local connection from the server
host proves nothing about DNS, firewall or published URL. Confirm the endpoint returned by
GetEndpoints uses the same externally reachable host and fixed port accepted at the network edge.

## 4. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Advertising a wildcard | clients try to dial `0.0.0.0` | advertise a DNS name/IP reachable by clients |
| Advertising loopback from a container | remote clients connect to themselves | use the external host/port mapping |
| Testing only on the server machine | DNS/firewall/proxy failure remains invisible | connect from a second machine |

**Exercise:** Review the same advertised URL for local, container and proxy modes. Success means
only the topology-appropriate combination is deployable and the report names the specific error or
warning.

## 5. Review boundary

This chapter reviews topology offline and checks the demo endpoint online. A full container test
must additionally prove the published port and DNS name from outside the container network.

## 6. What's next

Chapter 28 makes these deployment, security and model decisions observable in structured logs and
diagnostics without leaking credentials.
