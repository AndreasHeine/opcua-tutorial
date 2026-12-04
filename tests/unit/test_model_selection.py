"""Chapter 24: deterministic selection and refusal policy."""

from asyncua import ua

from opcua_toolkit import (
    CompanionProfileReport,
    CompanionRequirement,
    ComponentKind,
    DeclarationOverlap,
    DeclarationReport,
    ModelCandidate,
    ModellingRule,
    ModelOverlapReport,
    OverlapKind,
    RequirementFinding,
    RequirementLevel,
    SelectionOutcome,
    select_model,
)


def candidate(name: str, *, compliant: bool, vendor: bool = False) -> ModelCandidate:
    if compliant:
        findings: tuple[RequirementFinding, ...] = ()
    else:
        requirement = CompanionRequirement("Missing", "Required", RequirementLevel.MANDATORY)
        findings = (
            RequirementFinding(
                requirement=requirement,
                present=False,
                matches=False,
                reason="absent",
            ),
        )
    return ModelCandidate(name, CompanionProfileReport(name, findings), vendor)


def test_selects_highest_priority_compliant_profile() -> None:
    result = select_model((candidate("cs", compliant=True), candidate("vendor", compliant=True)))
    assert result.outcome is SelectionOutcome.PREFERRED
    assert result.selected == "cs"


def test_falls_back_only_after_a_rejected_profile() -> None:
    result = select_model(
        (candidate("cs", compliant=False), candidate("vendor", compliant=True, vendor=True))
    )
    assert result.outcome is SelectionOutcome.FALLBACK
    assert result.selected == "vendor"
    assert result.reviewed == ("cs", "vendor")


def test_overlap_conflict_refuses_browse_order_choice() -> None:
    declaration = DeclarationReport(
        "SetPoint",
        ComponentKind.COMPONENT,
        ua.NodeId("SetPoint", 2),
        ModellingRule.MANDATORY,
        None,
        "Double",
        -1,
        1,
        None,
    )
    conflict = ModelOverlapReport(
        "CompanionPump",
        "VendorPump",
        (
            DeclarationOverlap(
                "SetPoint", OverlapKind.CONFLICT, declaration, declaration, "conflict"
            ),
        ),
    )
    result = select_model(
        (candidate("cs", compliant=True), candidate("vendor", compliant=True)),
        (conflict,),
    )
    assert result.outcome is SelectionOutcome.REFUSED
    assert "do not choose by browse order" in result.reason
