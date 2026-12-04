"""Companion-specification model analysis (Part 6)."""

from __future__ import annotations

import dataclasses
from collections.abc import Iterable
from enum import StrEnum
from typing import Any

from opcua_toolkit.server.model import DeclarationReport, TypeReport


class OverlapKind(StrEnum):
    """How the same inherited declaration appears in two models."""

    IDENTICAL = "identical"
    COMPATIBLE = "compatible"
    CONFLICT = "conflict"
    UNIQUE = "unique"


@dataclasses.dataclass(frozen=True, slots=True)
class DeclarationOverlap:
    """One BrowseName's occurrence across two type reports."""

    name: str
    kind: OverlapKind
    left: DeclarationReport | None
    right: DeclarationReport | None
    reason: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe overlap finding."""
        return {
            "name": self.name,
            "kind": self.kind.value,
            "left": self.left.as_dict() if self.left else None,
            "right": self.right.as_dict() if self.right else None,
            "reason": self.reason,
        }


@dataclasses.dataclass(frozen=True, slots=True)
class ModelOverlapReport:
    """Deterministic comparison of two readable type models."""

    left_type: str
    right_type: str
    overlaps: tuple[DeclarationOverlap, ...]

    @property
    def conflicts(self) -> tuple[DeclarationOverlap, ...]:
        """Overlaps a client cannot resolve without a policy decision."""
        return tuple(item for item in self.overlaps if item.kind is OverlapKind.CONFLICT)

    @property
    def compatible(self) -> bool:
        """True when no declaration meaningfully disagrees."""
        return not self.conflicts

    def summary_line(self) -> str:
        """One line suitable for a commissioning report."""
        counts = {kind: sum(item.kind is kind for item in self.overlaps) for kind in OverlapKind}
        return (
            f"{self.left_type} + {self.right_type}: {counts[OverlapKind.CONFLICT]} conflict(s), "
            f"{counts[OverlapKind.IDENTICAL]} identical, "
            f"{counts[OverlapKind.COMPATIBLE]} compatible, "
            f"{counts[OverlapKind.UNIQUE]} unique"
        )

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe report."""
        return {
            "left_type": self.left_type,
            "right_type": self.right_type,
            "compatible": self.compatible,
            "overlaps": [overlap.as_dict() for overlap in self.overlaps],
        }


def analyze_type_overlap(left: TypeReport, right: TypeReport) -> ModelOverlapReport:
    """Compare all inherited and own declarations by case-sensitive BrowseName."""
    left_by_name = {declaration.browse_name: declaration for declaration in left.declarations}
    right_by_name = {declaration.browse_name: declaration for declaration in right.declarations}
    rows: list[DeclarationOverlap] = []
    for name in sorted(left_by_name.keys() | right_by_name.keys()):
        first = left_by_name.get(name)
        second = right_by_name.get(name)
        if first is None or second is None:
            rows.append(
                DeclarationOverlap(
                    name,
                    OverlapKind.UNIQUE,
                    first,
                    second,
                    "declared by only one model",
                )
            )
            continue
        kind, reason = _compare_declarations(first, second)
        rows.append(DeclarationOverlap(name, kind, first, second, reason))
    return ModelOverlapReport(left.browse_name, right.browse_name, tuple(rows))


def analyze_model_set(reports: Iterable[TypeReport]) -> tuple[ModelOverlapReport, ...]:
    """Compare each pair of type reports once, in input order."""
    models = tuple(reports)
    return tuple(
        analyze_type_overlap(models[first], models[second])
        for first in range(len(models))
        for second in range(first + 1, len(models))
    )


def _compare_declarations(
    left: DeclarationReport, right: DeclarationReport
) -> tuple[OverlapKind, str]:
    if (
        left.kind is right.kind
        and left.data_type == right.data_type
        and left.value_rank == right.value_rank
        and left.rule is right.rule
    ):
        return OverlapKind.IDENTICAL, "same kind, DataType, ValueRank and ModellingRule"
    if (
        left.kind is not right.kind
        or left.data_type != right.data_type
        or left.value_rank != right.value_rank
    ):
        return (
            OverlapKind.CONFLICT,
            "the same BrowseName denotes different NodeKind/DataType/ValueRank contracts",
        )
    # A rule overlap is safely compatible only when both models agree on presence.
    if left.rule is right.rule:
        return OverlapKind.IDENTICAL, "same contract after type-definition naming"
    if left.rule is None or right.rule is None:
        return OverlapKind.COMPATIBLE, "one declaration has no ModellingRule metadata"
    mandatory = "mandatory"
    if mandatory in {left.rule.value, right.rule.value}:
        return (
            OverlapKind.COMPATIBLE,
            "mandatory is stricter than the optional rule; retain mandatory",
        )
    return OverlapKind.CONFLICT, "ModellingRules cannot be reconciled without inventing semantics"


__all__ = [
    "DeclarationOverlap",
    "ModelOverlapReport",
    "OverlapKind",
    "analyze_model_set",
    "analyze_type_overlap",
]
