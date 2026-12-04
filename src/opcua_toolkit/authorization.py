"""Identity-to-role capabilities separate from Variable AccessLevel (Chapter 26)."""

from __future__ import annotations

import dataclasses
from enum import StrEnum
from typing import Any


class Capability(StrEnum):
    """Application operations that must be authorised independently."""

    BROWSE = "browse"
    READ = "read"
    WRITE = "write"
    CALL = "call"
    MANAGE_NODES = "manage_nodes"
    READ_HISTORY = "read_history"
    CONFIGURE = "configure"


@dataclasses.dataclass(frozen=True, slots=True)
class Role:
    """One named role and its exact capability grants."""

    name: str
    capabilities: frozenset[Capability]


@dataclasses.dataclass(frozen=True, slots=True)
class Identity:
    """Authenticated application identity and role membership."""

    name: str
    roles: tuple[str, ...]
    authenticated: bool = True


@dataclasses.dataclass(frozen=True, slots=True)
class AuthorizationDecision:
    """Allow/deny decision with enough evidence for audit logs."""

    identity: str
    capability: Capability
    allowed: bool
    reason: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe decision."""
        return {
            "identity": self.identity,
            "capability": self.capability.value,
            "allowed": self.allowed,
            "reason": self.reason,
        }


class RoleAuthorizer:
    """Resolve role memberships; deny unknown roles and anonymous privileged access."""

    def __init__(self, roles: tuple[Role, ...]) -> None:
        self._roles = {role.name: role for role in roles}
        if len(self._roles) != len(roles):
            raise ValueError("role names must be unique")

    def authorize(self, identity: Identity, capability: Capability) -> AuthorizationDecision:
        """Return an explicit decision; unknown identities/roles never inherit access."""
        if not identity.authenticated and capability not in (Capability.BROWSE, Capability.READ):
            return AuthorizationDecision(
                identity=identity.name,
                capability=capability,
                allowed=False,
                reason="unauthenticated identities are limited to browse/read",
            )
        unknown = tuple(role for role in identity.roles if role not in self._roles)
        if unknown:
            return AuthorizationDecision(
                identity=identity.name,
                capability=capability,
                allowed=False,
                reason=f"unknown role(s): {', '.join(unknown)}",
            )
        grants = [
            role
            for role in identity.roles
            if capability in self._roles[role].capabilities
        ]
        if grants:
            return AuthorizationDecision(
                identity=identity.name,
                capability=capability,
                allowed=True,
                reason=f"granted by role {', '.join(grants)}",
            )
        return AuthorizationDecision(
            identity=identity.name,
            capability=capability,
            allowed=False,
            reason=f"none of the assigned roles grant {capability.value}",
        )


OPERATOR = Role(
    "operator",
    frozenset((Capability.BROWSE, Capability.READ, Capability.WRITE, Capability.CALL)),
)
ENGINEER = Role(
    "engineer",
    frozenset(
        (
            Capability.BROWSE,
            Capability.READ,
            Capability.WRITE,
            Capability.CALL,
            Capability.MANAGE_NODES,
            Capability.READ_HISTORY,
            Capability.CONFIGURE,
        )
    ),
)
VIEWER = Role("viewer", frozenset((Capability.BROWSE, Capability.READ, Capability.READ_HISTORY)))


__all__ = [
    "ENGINEER",
    "OPERATOR",
    "VIEWER",
    "AuthorizationDecision",
    "Capability",
    "Identity",
    "Role",
    "RoleAuthorizer",
]
