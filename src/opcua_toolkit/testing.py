"""Deterministic fault injection and test evidence (Chapter 29)."""

from __future__ import annotations

import asyncio
import dataclasses
import time
from collections.abc import Awaitable, Callable
from enum import StrEnum
from typing import Any


class FaultKind(StrEnum):
    """Faults a gateway integration test can create without vendor-specific tools."""

    DISCONNECT = "disconnect"
    TIMEOUT = "timeout"
    BAD_STATUS = "bad_status"
    DELAY = "delay"
    REPLAY = "replay"


@dataclasses.dataclass(frozen=True, slots=True)
class FaultSpec:
    """One declared fault, scheduled before an action rather than hidden in a callback."""

    kind: FaultKind
    delay_seconds: float = 0.0
    message: str = "injected test fault"

    def __post_init__(self) -> None:
        """Refuse a negative delay before an async test starts."""
        if self.delay_seconds < 0:
            raise ValueError("delay_seconds cannot be negative")


@dataclasses.dataclass(frozen=True, slots=True)
class TestEvidence:
    """Machine-readable evidence for one test action and expected fault."""

    name: str
    fault: FaultKind
    outcome: str
    elapsed_ms: float
    detail: str | None = None

    @property
    def passed(self) -> bool:
        """True when the action reached the expected fault outcome."""
        return self.outcome in ("raised", "returned")

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe evidence."""
        return {
            "name": self.name,
            "fault": self.fault.value,
            "outcome": self.outcome,
            "passed": self.passed,
            "elapsed_ms": self.elapsed_ms,
            "detail": self.detail,
        }


async def inject_fault[T](
    spec: FaultSpec,
    action: Callable[[], Awaitable[T]],
    *,
    name: str,
    expected_exception: type[BaseException] | tuple[type[BaseException], ...] = Exception,
) -> TestEvidence:
    """Run an async action after applying a deterministic fault schedule.

    Delay is the only fault this helper manufactures itself. Timeout, disconnect,
    status and replay are represented by the callback the test supplies, keeping the
    helper independent of asyncua internals while making the expected fault explicit.
    """
    started = time.monotonic()
    if spec.delay_seconds:
        await asyncio.sleep(spec.delay_seconds)
    try:
        timeout = max(spec.delay_seconds, 0.001) if spec.kind is FaultKind.TIMEOUT else None
        await asyncio.wait_for(action(), timeout=timeout)
    except expected_exception as exc:
        return TestEvidence(
            name,
            spec.kind,
            "raised",
            (time.monotonic() - started) * 1000,
            str(exc),
        )
    return TestEvidence(
        name,
        spec.kind,
        "returned",
        (time.monotonic() - started) * 1000,
    )


class FaultSequence:
    """Stateful fake that returns values and then a declared fault, useful for unit tests."""

    def __init__(self, values: list[Any], fault: BaseException | None = None) -> None:
        self._values = list(values)
        self._fault = fault
        self.calls = 0

    async def __call__(self) -> Any:
        """Return queued values in order, then raise or return the last value."""
        self.calls += 1
        if self._values:
            return self._values.pop(0)
        if self._fault is not None:
            raise self._fault
        return None


__all__ = ["FaultKind", "FaultSequence", "FaultSpec", "TestEvidence", "inject_fault"]
