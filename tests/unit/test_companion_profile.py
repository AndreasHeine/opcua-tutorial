"""Chapter 22: normative and optional claims remain distinct."""

from asyncua import ua

from opcua_toolkit import (
    CompanionRequirement,
    ComponentKind,
    DeclarationReport,
    ModellingRule,
    RequirementLevel,
    TypeReport,
    check_companion_profile,
)


def type_report(*names: str) -> TypeReport:
    declarations = tuple(
        DeclarationReport(
            browse_name=name,
            kind=ComponentKind.COMPONENT,
            node_id=ua.NodeId(name, 2),
            rule=ModellingRule.OPTIONAL,
            type_definition_id=None,
            data_type="Double",
            value_rank=-1,
            access_mask=1,
            min_sampling_interval=None,
        )
        for name in names
    )
    return TypeReport(
        node_id=ua.NodeId("PumpType", 2),
        browse_name="PumpType",
        abstract=False,
        supertype_id=None,
        declarations=declarations,
    )


def test_optional_omission_is_allowed_but_mandatory_omission_blocks() -> None:
    requirements = (
        CompanionRequirement("PumpType", "Temperature", RequirementLevel.MANDATORY),
        CompanionRequirement("PumpType", "Diagnostics", RequirementLevel.OPTIONAL),
    )
    result = check_companion_profile("pump-base", requirements, (type_report("Pressure"),))
    assert not result.compliant
    assert len(result.blockers) == 1
    assert result.blockers[0].requirement.browse_name == "Temperature"


def test_present_optional_declaration_must_match_its_claim() -> None:
    requirement = CompanionRequirement(
        "PumpType", "Temperature", RequirementLevel.OPTIONAL, data_type="Float"
    )
    result = check_companion_profile("pump-base", (requirement,), (type_report("Temperature"),))
    assert not result.compliant
    assert "expected Float" in result.blockers[0].reason


def test_informative_claim_never_blocks_conformance() -> None:
    requirement = CompanionRequirement(
        "MissingType", "Hint", RequirementLevel.INFORMATIVE, source="figure 4"
    )
    result = check_companion_profile("examples", (requirement,), ())
    assert result.compliant
