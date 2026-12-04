"""Apply verified companion profile requirements through Chapter 16 authoring."""

from __future__ import annotations

import dataclasses

from opcua_toolkit.companion_profile import CompanionRequirement, RequirementLevel
from opcua_toolkit.errors import ConfigurationError
from opcua_toolkit.server.model import ComponentKind, ComponentSpec, ModellingRule, ObjectTypeSpec


@dataclasses.dataclass(frozen=True, slots=True)
class CompanionModel:
    """The exact type specs derived from one verified profile and their source names."""

    profile: str
    types: tuple[ObjectTypeSpec, ...]
    sources: tuple[str, ...]

    def as_dict(self) -> dict[str, object]:
        """JSON-safe model provenance."""
        return {
            "profile": self.profile,
            "type_names": [spec.name for spec in self.types],
            "sources": list(self.sources),
        }


def build_companion_model(
    profile: str, requirements: tuple[CompanionRequirement, ...]
) -> CompanionModel:
    """Derive authoring specs only from applicable Variable/Property requirements."""
    by_type: dict[str, list[CompanionRequirement]] = {}
    for requirement in requirements:
        if not requirement.source:
            raise ConfigurationError(
                f"{requirement.type_name}.{requirement.browse_name} has no source clause; "
                "a companion node must never be invented without traceable evidence"
            )
        if requirement.level in (RequirementLevel.CONDITIONAL, RequirementLevel.INFORMATIVE):
            raise ConfigurationError(
                f"{requirement.source} is {requirement.level.value}; resolve applicability "
                "before it can be converted into an address-space write"
            )
        if requirement.kind not in (ComponentKind.COMPONENT, ComponentKind.PROPERTY):
            raise ConfigurationError(
                f"{requirement.source} names {requirement.kind}; this chapter authorises only "
                "Variable Component/Property requirements with complete DataTypes"
            )
        if requirement.data_type is None:
            raise ConfigurationError(
                f"{requirement.source} does not name a DataType, so no valid Variable spec exists"
            )
        by_type.setdefault(requirement.type_name, []).append(requirement)

    types = tuple(_type_from_requirements(name, rows) for name, rows in by_type.items())
    sources = tuple(dict.fromkeys(row.source for row in requirements if row.source))
    return CompanionModel(profile, types, sources)


def _type_from_requirements(
    name: str, requirements: list[CompanionRequirement]
) -> ObjectTypeSpec:
    components: list[ComponentSpec] = []
    properties: list[ComponentSpec] = []
    for requirement in requirements:
        assert requirement.kind is not None
        assert requirement.data_type is not None
        rule = (
            ModellingRule.MANDATORY
            if requirement.level is RequirementLevel.MANDATORY
            else ModellingRule.OPTIONAL
        )
        spec = ComponentSpec(
            name=requirement.browse_name,
            data_type=requirement.data_type,
            rule=rule,
            description=f"Derived from {requirement.source}",
        )
        (components if requirement.kind is ComponentKind.COMPONENT else properties).append(spec)
    return ObjectTypeSpec(name=name, components=tuple(components), properties=tuple(properties))


__all__ = ["CompanionModel", "build_companion_model"]
