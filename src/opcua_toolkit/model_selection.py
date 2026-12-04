"""Deterministic model selection for servers exposing multiple semantics (Chapter 24)."""

from __future__ import annotations

import dataclasses
from enum import StrEnum
from typing import Any

from opcua_toolkit.companion import ModelOverlapReport
from opcua_toolkit.companion_profile import CompanionProfileReport


class SelectionOutcome(StrEnum):
    """How an application resolved the available information models."""

    PREFERRED = "preferred"
    FALLBACK = "fallback"
    REFUSED = "refused"


@dataclasses.dataclass(frozen=True, slots=True)
class ModelCandidate:
    """One profile result in explicit priority order."""

    name: str
    profile: CompanionProfileReport
    vendor_extension: bool = False


@dataclasses.dataclass(frozen=True, slots=True)
class ModelSelection:
    """Chosen profile or refusal, with the complete reviewed evidence."""

    outcome: SelectionOutcome
    selected: str | None
    reason: str
    reviewed: tuple[str, ...]

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe selection audit record."""
        return {
            "outcome": self.outcome.value,
            "selected": self.selected,
            "reason": self.reason,
            "reviewed": list(self.reviewed),
        }


def select_model(
    candidates: tuple[ModelCandidate, ...],
    overlaps: tuple[ModelOverlapReport, ...] = (),
    *,
    refuse_conflicts: bool = True,
) -> ModelSelection:
    """Choose the first compliant candidate unless overlap policy refuses the model set."""
    if not candidates:
        return ModelSelection(
            SelectionOutcome.REFUSED, None, "no model candidates were supplied", ()
        )
    conflict_rows = [report for report in overlaps if not report.compatible]
    if conflict_rows and refuse_conflicts:
        names = ", ".join(
            f"{report.left_type}/{report.right_type}" for report in conflict_rows
        )
        return ModelSelection(
            SelectionOutcome.REFUSED,
            None,
            f"overlap conflict(s) between {names}; do not choose by browse order",
            tuple(candidate.name for candidate in candidates),
        )
    for position, candidate in enumerate(candidates):
        if candidate.profile.compliant:
            return ModelSelection(
                SelectionOutcome.PREFERRED if position == 0 else SelectionOutcome.FALLBACK,
                candidate.name,
                (
                    "selected the highest-priority compliant "
                    f"{'vendor fallback' if candidate.vendor_extension else 'profile'}"
                ),
                tuple(item.name for item in candidates[: position + 1]),
            )
    names = ", ".join(candidate.name for candidate in candidates)
    return ModelSelection(
        SelectionOutcome.REFUSED,
        None,
        f"none of the candidates is compliant: {names}",
        tuple(candidate.name for candidate in candidates),
    )


__all__ = ["ModelCandidate", "ModelSelection", "SelectionOutcome", "select_model"]
