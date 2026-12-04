"""Chapter 21 overlap/inheritance decisions before a companion model is applied."""

from asyncua import ua

from opcua_toolkit import (
    ComponentKind,
    DeclarationReport,
    ModellingRule,
    OverlapKind,
    TypeReport,
    analyze_type_overlap,
)


def declaration(name: str, data_type: str = "Double", rule: ModellingRule = ModellingRule.OPTIONAL):
    return DeclarationReport(
        browse_name=name,
        kind=ComponentKind.COMPONENT,
        node_id=ua.NodeId(name, 2),
        rule=rule,
        type_definition_id=None,
        data_type=data_type,
        value_rank=-1,
        access_mask=1,
        min_sampling_interval=None,
    )


def report(name: str, *declarations: DeclarationReport) -> TypeReport:
    return TypeReport(
        node_id=ua.NodeId(name, 2),
        browse_name=name,
        abstract=False,
        supertype_id=None,
        declarations=tuple(declarations),
    )


def test_identical_and_unique_declarations_are_not_conflicts() -> None:
    result = analyze_type_overlap(
        report("Companion", declaration("Temperature")),
        report("Vendor", declaration("Temperature"), declaration("Serial", "String")),
    )
    assert result.compatible
    assert {row.name: row.kind for row in result.overlaps} == {
        "Serial": OverlapKind.UNIQUE,
        "Temperature": OverlapKind.IDENTICAL,
    }


def test_different_data_type_for_same_browse_name_is_conflict() -> None:
    result = analyze_type_overlap(
        report("Companion", declaration("SetPoint", "Float")),
        report("Vendor", declaration("SetPoint", "Double")),
    )
    assert not result.compatible
    assert result.conflicts[0].name == "SetPoint"


def test_mandatory_tightens_optional_without_conflict() -> None:
    result = analyze_type_overlap(
        report("Companion", declaration("Temperature")),
        report("Vendor", declaration("Temperature", rule=ModellingRule.MANDATORY)),
    )
    assert result.compatible
    assert result.overlaps[0].kind is OverlapKind.COMPATIBLE
