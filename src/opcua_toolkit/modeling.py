"""OPC UA modelling recommendations inspired by OPC 11030 (bonus chapter)."""

from __future__ import annotations

import dataclasses
import re
from enum import StrEnum
from typing import Any

from opcua_toolkit.server.model import MethodSpec, ModellingRule, TypeReport


class ModelingSeverity(StrEnum):
    """How strongly a best-practice finding should influence review."""

    RECOMMENDATION = "recommendation"
    COMPATIBILITY = "compatibility"


_PASCAL_NAME = re.compile(r"^[A-Z][A-Za-z0-9_]*$")
_SAFE_NAME = re.compile(r"^[A-Za-z0-9_]+$")


@dataclasses.dataclass(frozen=True, slots=True)
class ModelingFinding:
    """One actionable modelling review finding."""

    severity: ModelingSeverity
    subject: str
    message: str
    source: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe finding."""
        return {
            "severity": self.severity.value,
            "subject": self.subject,
            "message": self.message,
            "source": self.source,
        }


def review_browse_name(
    name: str, *, kind: str, namespace_matches_node: bool = True
) -> tuple[ModelingFinding, ...]:
    """Review one BrowseName's string and namespace relationship."""
    findings: list[ModelingFinding] = []
    source = "OPC-11030 2.1"
    if not _SAFE_NAME.fullmatch(name):
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "use only letters, digits or underscore unless the name is explicitly exceptional",
                source,
            )
        )
    if not _PASCAL_NAME.fullmatch(name):
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "use PascalCase, including acronyms and abbreviations",
                source,
            )
        )
    if kind == "object_type" and not name.endswith("Type"):
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "ObjectType BrowseNames should end in Type",
                "OPC-11030 2.1.3",
            )
        )
    if kind == "variable_type" and not name.endswith("Type"):
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "VariableType BrowseNames should end in Type or VariableType",
                "OPC-11030 2.1.3",
            )
        )
    if kind == "reference_type" and name.endswith("Type"):
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "ReferenceType names should describe the relationship, not end in Type",
                "OPC-11030 2.1.3",
            )
        )
    if not namespace_matches_node:
        findings.append(
            ModelingFinding(
                ModelingSeverity.RECOMMENDATION,
                name,
                "use the defining Node's namespace for BrowseName unless a specific "
                "model rule says otherwise",
                source,
            )
        )
    return tuple(findings)


def review_type_evolution(old: TypeReport, new: TypeReport) -> tuple[ModelingFinding, ...]:
    """Review a same-namespace model revision for documented breaking changes."""
    source = "OPC-11030 3.2"
    findings: list[ModelingFinding] = []
    old_by_name = {row.browse_name: row for row in old.declarations}
    new_by_name = {row.browse_name: row for row in new.declarations}
    for name, previous in old_by_name.items():
        replacement = new_by_name.get(name)
        if replacement is None:
            findings.append(
                ModelingFinding(
                    ModelingSeverity.COMPATIBILITY,
                    name,
                    "published Nodes shall not be removed from the existing namespace",
                    "OPC-11030 3.2.16",
                )
            )
            continue
        if (
            previous.data_type != replacement.data_type
            or previous.value_rank != replacement.value_rank
        ):
            findings.append(
                ModelingFinding(
                    ModelingSeverity.COMPATIBILITY,
                    name,
                    "DataType and ValueRank shall not change in the existing type contract",
                    "OPC-11030 3.2.12",
                )
            )
        if previous.rule is ModellingRule.OPTIONAL and replacement.rule is ModellingRule.MANDATORY:
            findings.append(
                ModelingFinding(
                    ModelingSeverity.COMPATIBILITY,
                    name,
                    "do not add a mandatory requirement to an existing type; "
                    "use a subtype or profile",
                    "OPC-11030 3.2.1",
                )
            )
    for name, current in new_by_name.items():
        if name not in old_by_name and current.rule is ModellingRule.MANDATORY:
            findings.append(
                ModelingFinding(
                    ModelingSeverity.COMPATIBILITY,
                    name,
                    "new mandatory declarations break old-server compatibility "
                    "in the same namespace",
                    "OPC-11030 3.2.1",
                )
            )
    if old.node_id != new.node_id and old.browse_name == new.browse_name:
        findings.append(
            ModelingFinding(
                ModelingSeverity.COMPATIBILITY,
                old.browse_name,
                "changing a published NodeId creates a breaking type identity change",
                source,
            )
        )
    return tuple(findings)


def method_signature_changed(old: MethodSpec, new: MethodSpec) -> bool:
    """Whether either argument sequence changed, independent of descriptions."""
    old_signature = tuple((row.name, str(row.data_type), row.rank) for row in old.inputs)
    old_signature += tuple((row.name, str(row.data_type), row.rank) for row in old.outputs)
    new_signature = tuple((row.name, str(row.data_type), row.rank) for row in new.inputs)
    new_signature += tuple((row.name, str(row.data_type), row.rank) for row in new.outputs)
    return old_signature != new_signature


def review_method_evolution(old: MethodSpec, new: MethodSpec) -> tuple[ModelingFinding, ...]:
    """Refuse a changed Method signature; recommend a new Method instead."""
    if not method_signature_changed(old, new):
        return ()
    return (
        ModelingFinding(
            ModelingSeverity.COMPATIBILITY,
            old.name,
            "Method signatures shall not change; define a new Method BrowseName and signature",
            "OPC-11030 3.2.11",
        ),
    )


__all__ = [
    "ModelingFinding",
    "ModelingSeverity",
    "method_signature_changed",
    "review_browse_name",
    "review_method_evolution",
    "review_type_evolution",
]
