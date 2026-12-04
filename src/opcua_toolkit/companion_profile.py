"""Companion specification requirement profiles (Chapter 22)."""

from __future__ import annotations

import dataclasses
from enum import StrEnum
from typing import Any

from opcua_toolkit.server.model import ComponentKind, TypeReport


class RequirementLevel(StrEnum):
    """Normative strength of a companion-spec claim."""

    MANDATORY = "mandatory"
    OPTIONAL = "optional"
    CONDITIONAL = "conditional"
    INFORMATIVE = "informative"


@dataclasses.dataclass(frozen=True, slots=True)
class CompanionRequirement:
    """One checkable address-space claim quoted or derived from a profile."""

    type_name: str
    browse_name: str
    level: RequirementLevel
    kind: ComponentKind | None = None
    data_type: str | None = None
    condition: str = ""
    source: str = ""

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe requirement."""
        return {
            "type_name": self.type_name,
            "browse_name": self.browse_name,
            "level": self.level.value,
            "kind": self.kind.value if self.kind else None,
            "data_type": self.data_type,
            "condition": self.condition,
            "source": self.source,
        }


@dataclasses.dataclass(frozen=True, slots=True)
class RequirementFinding:
    """Result of checking one profile requirement against one server type report."""

    requirement: CompanionRequirement
    present: bool
    matches: bool
    reason: str

    @property
    def compliant(self) -> bool:
        """Mandatory absent is failure; optional absent is explicitly allowed."""
        if self.requirement.level is RequirementLevel.OPTIONAL:
            return not self.present or self.matches
        if self.requirement.level is RequirementLevel.INFORMATIVE:
            return True
        return self.present and self.matches

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe finding."""
        return {
            **self.requirement.as_dict(),
            "present": self.present,
            "matches": self.matches,
            "compliant": self.compliant,
            "reason": self.reason,
        }


@dataclasses.dataclass(frozen=True, slots=True)
class CompanionProfileReport:
    """Profile name, all findings, and one blocking verdict."""

    profile: str
    findings: tuple[RequirementFinding, ...]

    @property
    def compliant(self) -> bool:
        """True when all applicable normative/conditional checks passed."""
        return all(finding.compliant for finding in self.findings)

    @property
    def blockers(self) -> tuple[RequirementFinding, ...]:
        """Non-compliant findings requiring a decision before certification."""
        return tuple(finding for finding in self.findings if not finding.compliant)

    def summary_line(self) -> str:
        """One line for CI and review reports."""
        verdict = "compliant" if self.compliant else f"{len(self.blockers)} blocker(s)"
        return f"profile {self.profile}: {len(self.findings)} requirement(s), {verdict}"

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe report."""
        return {
            "profile": self.profile,
            "compliant": self.compliant,
            "findings": [finding.as_dict() for finding in self.findings],
        }


def check_companion_profile(
    profile: str,
    requirements: tuple[CompanionRequirement, ...],
    reports: tuple[TypeReport, ...],
) -> CompanionProfileReport:
    """Check a profile against server type reports, without guessing omitted context."""
    by_type = {report.browse_name: report for report in reports}
    findings: list[RequirementFinding] = []
    for requirement in requirements:
        report = by_type.get(requirement.type_name)
        if report is None:
            findings.append(
                RequirementFinding(
                    requirement=requirement,
                    present=False,
                    matches=False,
                    reason=f"type {requirement.type_name} is absent from the server reports",
                )
            )
            continue
        declaration = report.declaration(requirement.browse_name)
        if declaration is None:
            findings.append(
                RequirementFinding(
                    requirement=requirement,
                    present=False,
                    matches=False,
                    reason="declaration absent",
                )
            )
            continue
        errors = []
        if requirement.kind is not None and declaration.kind is not requirement.kind:
            errors.append(f"kind is {declaration.kind.value}, expected {requirement.kind.value}")
        if requirement.data_type is not None and declaration.data_type != requirement.data_type:
            errors.append(f"DataType is {declaration.data_type}, expected {requirement.data_type}")
        matches = not errors
        findings.append(
            RequirementFinding(
                requirement=requirement,
                present=True,
                matches=matches,
                reason="matches profile" if matches else "; ".join(errors),
            )
        )
    return CompanionProfileReport(profile, tuple(findings))


__all__ = [
    "CompanionProfileReport",
    "CompanionRequirement",
    "RequirementFinding",
    "RequirementLevel",
    "check_companion_profile",
]
