"""Chapter 28: structured, redacted diagnostics for a gateway decision.

Modes: offline
Learning goal: Emit structured diagnostics without leaking credentials.
Invocation: uv run python examples/ch28_logging_diagnostics.py
"""

from __future__ import annotations

import logging

from opcua_toolkit import configure_logging, log_with


def main() -> None:
    """Emit one plain and one JSON-style structured operational decision."""
    logger = logging.getLogger("opcua_tutorial.chapter28")
    configure_logging("INFO", json_output=True)
    log_with(
        logger,
        logging.INFO,
        "endpoint selected",
        fields={
            "endpoint": "opc.tcp://gateway.example:4840",
            "security_policy": "Basic256Sha256",
            "application_uri": "urn:plant:gateway",
            "password": "must-not-appear",
            "source_timestamp": "2026-01-01T00:00:00+00:00",
            "status": "Good",
        },
    )


if __name__ == "__main__":
    main()
