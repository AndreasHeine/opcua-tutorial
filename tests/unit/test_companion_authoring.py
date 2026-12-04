"""Chapter 23: only evidence-complete requirements become nodes."""

import pytest

from opcua_toolkit import (
    CompanionRequirement,
    ComponentKind,
    ConfigurationError,
    ModellingRule,
    RequirementLevel,
    build_companion_model,
)


def requirement(**overrides: object) -> CompanionRequirement:
    values: dict[str, object] = {
        "type_name": "CompanionMachineType",
        "browse_name": "Temperature",
        "level": RequirementLevel.MANDATORY,
        "kind": ComponentKind.COMPONENT,
        "data_type": "Double",
        "source": "OPC companion draft table 1, row 4",
    }
    values.update(overrides)
    return CompanionRequirement(**values)  # type: ignore[arg-type]


def test_complete_requirements_become_a_typed_model() -> None:
    model = build_companion_model("Machine profile", (requirement(),))
    spec = model.types[0]
    assert spec.name == "CompanionMachineType"
    assert spec.components[0].data_type_text == "Double"
    assert spec.components[0].rule is ModellingRule.MANDATORY
    assert spec.components[0].description == "Derived from OPC companion draft table 1, row 4"


@pytest.mark.parametrize("level", [RequirementLevel.CONDITIONAL, RequirementLevel.INFORMATIVE])
def test_unresolved_or_informative_claims_are_not_authored(level: RequirementLevel) -> None:
    with pytest.raises(ConfigurationError, match="resolve applicability"):
        build_companion_model("x", (requirement(level=level),))


def test_missing_evidence_or_data_type_is_refused() -> None:
    with pytest.raises(ConfigurationError, match="no source clause"):
        build_companion_model("x", (requirement(source=""),))
    with pytest.raises(ConfigurationError, match="does not name a DataType"):
        build_companion_model("x", (requirement(data_type=None),))
