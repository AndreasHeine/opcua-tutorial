"""Chapter 25: inspect endpoint policy/mode and certificate identity before trust.

Run against an existing server, or use ``--demo`` for the tutorial's unsecured endpoint:

    uv run python examples/ch25_security_certificates.py --demo

Modes: demo, endpoint
Learning goal: Bind policy/mode selection to certificate fingerprint and ApplicationURI trust.
Invocation: uv run python examples/ch25_security_certificates.py --demo
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from _support import bullet, heading
from opcua_toolkit import (
    ClientSettings,
    DemoServer,
    DemoServerConfig,
    EndpointDiscovery,
    read_certificate,
)


async def inspect(endpoint_url: str, certificate: Path | None) -> None:
    """Print endpoint negotiation and optionally inspect one PEM/DER certificate."""
    settings = ClientSettings(endpoint_url=endpoint_url)
    endpoints = await EndpointDiscovery(settings).list_endpoints()
    heading("1. Security is an offered endpoint tuple, not a URL flag")
    for endpoint in endpoints:
        bullet(endpoint.line())
        bullet(
            f"ApplicationURI={endpoint.application_uri} "
            f"certificate={endpoint.has_server_certificate}"
        )
    if certificate is not None:
        heading("2. Certificate identity must be checked independently of the endpoint")
        bullet(str(read_certificate(certificate).as_dict()))


async def demo(certificate: Path | None) -> None:
    """Start the tutorial server and inspect its endpoint from a client discovery call."""
    server = DemoServer(DemoServerConfig(port=0, simulate=False))
    await server.start()
    try:
        await inspect(server.endpoint, certificate)
    finally:
        await server.stop()


def main() -> None:
    """Choose an endpoint and optional offline certificate inspection."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--demo", action="store_true")
    parser.add_argument("--endpoint", default="opc.tcp://127.0.0.1:4840")
    parser.add_argument("--certificate", type=Path)
    args = parser.parse_args()
    asyncio.run(demo(args.certificate) if args.demo else inspect(args.endpoint, args.certificate))


if __name__ == "__main__":
    main()
