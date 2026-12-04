"""Chapter 28 structured logs are both machine-readable and secret-safe."""

import json
import logging
from typing import Any, cast

from opcua_toolkit import JsonFormatter, redact_fields
from opcua_toolkit.diagnostics import log_with


def test_nested_secrets_are_redacted_without_mutation() -> None:
    fields = {
        "endpoint": "opc.tcp://plant",
        "security": {"private_key_password": "hunter2", "policy": "Basic256Sha256"},
        "tokens": [{"auth_token": "abc"}],
    }
    result = redact_fields(fields)
    assert result["security"]["private_key_password"] == "[REDACTED]"
    tokens = cast("list[dict[str, Any]]", result["tokens"])
    assert tokens[0]["auth_token"] == "[REDACTED]"
    original_security = cast("dict[str, Any]", fields["security"])
    assert original_security["private_key_password"] == "hunter2"


def test_json_formatter_redacts_extra_fields_and_stays_one_line() -> None:
    record = logging.LogRecord(
        "chapter28", logging.INFO, __file__, 1, "connected", (), None
    )
    record.extra_fields = {"username": "reader", "password": "secret"}
    payload = json.loads(JsonFormatter().format(record))
    assert payload["message"] == "connected"
    assert payload["password"] == "[REDACTED]"
    assert "\n" not in JsonFormatter().format(record)


def test_log_with_keeps_model_fields_and_inline_overrides() -> None:
    logger = logging.Logger("chapter28")
    captured: list[logging.LogRecord] = []
    class Handler(logging.Handler):
        def emit(self, record: logging.LogRecord) -> None:
            captured.append(record)
    logger.addHandler(Handler())
    log_with(logger, logging.WARNING, "degraded", fields={"status": 100}, reason="old")
    assert captured[0].__dict__["extra_fields"] == {"status": 100, "reason": "old"}
