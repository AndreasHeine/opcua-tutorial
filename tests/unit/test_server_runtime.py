"""Unit rules for Chapter 18 server runtime reports."""

from asyncua import ua

from opcua_toolkit import MethodCallObservation, RuntimeNodeSpec


def test_call_observation_is_json_safe() -> None:
    report = MethodCallObservation(
        ua.NodeId("Line.Reset", 2),
        ua.NodeId("Line", 2),
        1,
        ok=False,
        error="rejected",
    )
    assert report.as_dict() == {
        "method_id": "ns=2;s=Line.Reset",
        "parent_id": "ns=2;s=Line",
        "input_count": 1,
        "ok": False,
        "error": "rejected",
    }


def test_runtime_spec_preserves_wire_type_and_ownership_defaults() -> None:
    spec = RuntimeNodeSpec("BatchMode", ua.VariantType.UInt32, 1)
    assert spec.data_type is ua.VariantType.UInt32
    assert not spec.writable
