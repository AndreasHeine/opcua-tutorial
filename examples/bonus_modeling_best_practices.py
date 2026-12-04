"""Bonus chapter: review common OPC UA information-modelling choices.

Source: OPC-11030, OPC UA Modelling Best Practices, Version 1.03.04, published 2026-11-17.
SPDX-FileCopyrightText: Copyright (C) 2026 OPC Federation AISBL
SPDX-License-Identifier: LicenseRef-OPC-Specification-1.15
License: https://opcfoundation.org/license/specifications/1.15/

Modes: offline
Learning goal: Review naming, compatibility and Method signature changes before publishing a model.
Invocation: uv run python examples/bonus_modeling_best_practices.py
"""

from __future__ import annotations

from _support import bullet, heading
from opcua_toolkit import review_browse_name


def main() -> None:
    """Show why a stable, readable model is a compatibility decision."""
    heading("1. BrowseNames are public paths, not private variable names")
    for name in ("pump-status", "PumpStatus", "PumpStatusType"):
        findings = review_browse_name(name, kind="object_type")
        text = ", ".join(finding.message for finding in findings) or "no finding"
        bullet(f"{name}: {text}")

    heading("2. Compatibility review belongs before a NodeSet is published")
    bullet(
        "new optional declarations may be compatible; new mandatory declarations need "
        "a subtype/profile"
    )
    bullet("Method, DataType, ValueRank and ArrayDimensions changes require a deliberate migration")
    bullet("a new Namespace is the breaking-change option when old and new models must coexist")


if __name__ == "__main__":
    main()
