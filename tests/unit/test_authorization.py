"""Chapter 26: identity, role and Variable access are distinct."""

import pytest

from opcua_toolkit import ENGINEER, OPERATOR, VIEWER, Capability, Identity, RoleAuthorizer


def test_viewer_can_read_but_not_write_or_manage_nodes() -> None:
    auth = RoleAuthorizer((VIEWER, OPERATOR, ENGINEER))
    viewer = Identity("monitor", ("viewer",))
    assert auth.authorize(viewer, Capability.READ).allowed
    assert not auth.authorize(viewer, Capability.WRITE).allowed
    assert not auth.authorize(viewer, Capability.MANAGE_NODES).allowed


def test_unknown_role_denies_instead_of_accidentally_inheriting() -> None:
    decision = RoleAuthorizer((OPERATOR,)).authorize(
        Identity("typo", ("operators",)), Capability.READ
    )
    assert not decision.allowed
    assert "unknown role" in decision.reason


def test_anonymous_identity_is_denied_privileged_capabilities() -> None:
    decision = RoleAuthorizer((ENGINEER,)).authorize(
        Identity("anonymous", ("engineer",), authenticated=False), Capability.MANAGE_NODES
    )
    assert not decision.allowed
    assert "unauthenticated" in decision.reason


def test_duplicate_role_names_are_configuration_errors() -> None:
    with pytest.raises(ValueError, match="unique"):
        RoleAuthorizer((VIEWER, VIEWER))
