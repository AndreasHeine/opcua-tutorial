"""Chapter 29: reproducible fault injection and evidence."""

import asyncio

import pytest

from opcua_toolkit import FaultKind, FaultSequence, FaultSpec, inject_fault


@pytest.mark.asyncio
async def test_expected_disconnect_is_recorded_not_swallowed() -> None:
    async def fail() -> None:
        raise ConnectionError("server vanished")

    evidence = await inject_fault(
        FaultSpec(FaultKind.DISCONNECT),
        fail,
        name="disconnect recovery",
        expected_exception=ConnectionError,
    )
    assert evidence.passed
    assert evidence.outcome == "raised"
    assert evidence.detail == "server vanished"


@pytest.mark.asyncio
async def test_timeout_fault_has_deterministic_exception_evidence() -> None:
    async def slow() -> None:
        await asyncio.sleep(0.1)

    evidence = await inject_fault(
        FaultSpec(FaultKind.TIMEOUT, delay_seconds=0.001),
        slow,
        name="request timeout",
        expected_exception=TimeoutError,
    )
    assert evidence.fault is FaultKind.TIMEOUT
    assert evidence.outcome == "raised"


@pytest.mark.asyncio
async def test_sequence_supports_replay_then_failure() -> None:
    source = FaultSequence([1, 1], ConnectionError("link down"))
    assert await source() == 1
    assert await source() == 1
    with pytest.raises(ConnectionError):
        await source()


def test_fault_delay_cannot_run_backwards() -> None:
    with pytest.raises(ValueError, match="cannot be negative"):
        FaultSpec(FaultKind.DELAY, delay_seconds=-1)
