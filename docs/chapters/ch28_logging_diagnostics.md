# Chapter 28 - Logging and diagnostics

*Part 8 · status: built and tested · example: `examples/ch28_logging_diagnostics.py` · tests:
`tests/unit/test_diagnostics.py`*

## 1. A log line is an interface

A useful OPC UA log says enough to correlate an operational decision without becoming a packet dump:

- endpoint/ApplicationURI, security policy/mode and selection reason;
- NodeId, StatusCode, SourceTimestamp, queue/replay state when data is involved;
- subscription/monitored item ids and revision values;
- profile/model selected and source of any conformance blocker;
- elapsed/service-limit information sufficient to reproduce pressure or failure.

`JsonFormatter` emits one JSON object per record. `log_with` accepts a model's `as_dict()` fields as
a mapping and appends explicit inline fields without positional-string parsing.

## 2. Redaction is structural

Passwords, authentication tokens and private-key passwords must never be “temporarily logged”
while diagnosing a connection. `redact_fields` recursively copies mappings and replaces sensitive
keys with `[REDACTED]`. Matching is case-insensitive and recognizes separator variants and keys
ending in `_password`.

Human text and exception messages can still contain a secret supplied by a third-party library.
Applications should therefore avoid interpolating credentials into messages, and should review
exception strings before sending logs off-host. Structural redaction covers fields the application
controls without mutating the original model/config object.

```python
log_with(
    logger,
    logging.INFO,
    "endpoint selected",
    fields={
        "endpoint": endpoint_url,
        "security_policy": policy,
        "password": configured_password,
    },
)
```

## 3. Run and verify

```console
uv run python examples/ch28_logging_diagnostics.py
```

The JSON line must parse as a whole, retain policy/endpoint/status/source time, and contain no
password value. In a collector such as jq or the target log backend, verify one line per record and
that exceptions are a string field rather than newline-separated malformed JSON.

Chapter 29 turns these diagnostic fields into assertions and fault-injection checkpoints; Chapter
30 exposes selected health/log-safe summaries through external interfaces.
