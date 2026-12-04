"""Machine-readable learning metadata for runnable chapter examples."""

from __future__ import annotations

import ast
import dataclasses
from enum import StrEnum
from pathlib import Path
from typing import Any


class ExampleMode(StrEnum):
    """How an example obtains or models the system it teaches."""

    DEMO = "demo"
    ENDPOINT = "endpoint"
    OWNED_SERVER = "owned-server"
    OFFLINE = "offline"


@dataclasses.dataclass(frozen=True, slots=True)
class ExampleContract:
    """One chapter script's run contract, extracted from its module docstring."""

    path: Path
    modes: tuple[ExampleMode, ...]
    learning_goal: str
    invocation: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe example contract."""
        return {
            "path": str(self.path),
            "modes": [mode.value for mode in self.modes],
            "learning_goal": self.learning_goal,
            "invocation": self.invocation,
        }


def read_example_contract(path: Path) -> ExampleContract:
    """Read explicit ``Modes:``, ``Learning goal:`` and ``Invocation:`` docstring lines."""
    module = ast.parse(path.read_text(encoding="utf-8"))
    doc = ast.get_docstring(module, clean=True) or ""
    fields = _doc_fields(doc)
    raw_modes = fields.get("Modes", "")
    modes = tuple(ExampleMode(item.strip()) for item in raw_modes.split(",") if item.strip())
    if not modes:
        raise ValueError(f"{path} has no Modes: docstring field")
    learning_goal = fields.get("Learning goal", "").strip()
    invocation = fields.get("Invocation", "").strip()
    if not learning_goal:
        raise ValueError(f"{path} has no Learning goal: docstring field")
    if not invocation.startswith("uv run python"):
        raise ValueError(f"{path} Invocation must be an executable 'uv run python' command")
    return ExampleContract(path, modes, learning_goal, invocation)


def all_example_contracts(root: Path) -> tuple[ExampleContract, ...]:
    """Read and validate every numbered chapter script once."""
    numbered = sorted(root.glob("ch*.py"))
    return tuple(read_example_contract(path) for path in numbered)


def _doc_fields(doc: str) -> dict[str, str]:
    fields: dict[str, str] = {}
    current: str | None = None
    for line in doc.splitlines():
        if ":" in line:
            key, value = line.split(":", 1)
            if key.strip() in {"Modes", "Learning goal", "Invocation"}:
                current = key.strip()
                fields[current] = value.strip()
                continue
        if current is not None and line.startswith("  "):
            fields[current] = f"{fields[current]} {line.strip()}"
        elif line.strip():
            current = None
    return fields


__all__ = ["ExampleContract", "ExampleMode", "all_example_contracts", "read_example_contract"]
