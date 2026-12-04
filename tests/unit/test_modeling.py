"""Bonus chapter: practical checks for OPC 11030 modelling recommendations."""

from asyncua import ua

from opcua_toolkit import (
    ComponentKind,
    DeclarationReport,
    MethodArgumentSpec,
    MethodSpec,
    ModellingRule,
    TypeReport,
    method_signature_changed,
    review_browse_name,
    review_method_evolution,
    review_type_evolution,
)


def declaration(
    name: str, *, data_type: str = "Double", rule: ModellingRule = ModellingRule.OPTIONAL
):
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


def model(*declarations: DeclarationReport, node_id: ua.NodeId | None = None) -> TypeReport:
    return TypeReport(
        node_id=node_id or ua.NodeId("PumpType", 2),
        browse_name="PumpType",
        abstract=False,
        supertype_id=None,
        declarations=tuple(declarations),
    )


def test_browse_name_review_checks_pascal_case_suffix_and_namespace() -> None:
    findings = review_browse_name("pump-status", kind="object_type", namespace_matches_node=False)
    text = " ".join(finding.message for finding in findings)
    assert "PascalCase" in text
    assert "end in Type" in text
    assert "namespace" in text
    assert review_browse_name("PumpStatusType", kind="object_type") == ()


def test_type_evolution_refuses_removal_and_new_mandatory_parts() -> None:
    old = model(declaration("Pressure"))
    new = model(declaration("NewRequired", rule=ModellingRule.MANDATORY))
    findings = review_type_evolution(old, new)
    assert {finding.subject for finding in findings} == {"Pressure", "NewRequired"}
    assert all(finding.severity.value == "compatibility" for finding in findings)


def test_type_evolution_refuses_data_type_changes() -> None:
    old = model(declaration("Pressure", data_type="Float"))
    new = model(declaration("Pressure", data_type="Double"))
    assert review_type_evolution(old, new)[0].subject == "Pressure"


def test_method_signature_changes_require_a_new_method() -> None:
    old = MethodSpec(
        name="Configure",
        inputs=(MethodArgumentSpec(name="SetPoint", data_type="Float"),),
    )
    new = MethodSpec(
        name="Configure",
        inputs=(MethodArgumentSpec(name="SetPoint", data_type="Double"),),
    )
    assert method_signature_changed(old, new)
    assert "shall not change" in review_method_evolution(old, new)[0].message
