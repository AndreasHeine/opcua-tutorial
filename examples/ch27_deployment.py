"""Chapter 27: review bind host, advertised URL and proxy/container placement.

Modes: offline
Learning goal: Distinguish bind topology from the endpoint clients are told to dial.
Invocation: uv run python examples/ch27_deployment.py
"""

from __future__ import annotations

import argparse

from _support import bullet, heading
from opcua_toolkit import review_deployment


def main() -> None:
    """Review one deployment tuple without opening sockets."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--bind-host", default="127.0.0.1")
    parser.add_argument("--advertised-url", default="opc.tcp://127.0.0.1:4840")
    parser.add_argument("--container", action="store_true")
    parser.add_argument("--proxy", action="store_true")
    args = parser.parse_args()
    report = review_deployment(
        bind_host=args.bind_host,
        advertised_url=args.advertised_url,
        inside_container=args.container,
        proxy=args.proxy,
    )
    heading("1. A reachable bind is not the same as a valid advertised destination")
    bullet(report.summary_line())
    for finding in report.findings or ():
        bullet(f"{finding.severity.value}: {finding.message}")


if __name__ == "__main__":
    main()
