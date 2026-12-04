# Chapter 26 - Users, roles and permissions

*Part 7 · status: built and tested · example: `examples/ch26_users_roles_permissions.py` · tests:
`tests/unit/test_authorization.py`, `tests/integration/test_authorization.py`*

## 1. Four different things

**Learning goal:** Separate authenticated identity, role capability, Variable access metadata and
server-side service enforcement before making an authorization decision.

- Authentication proves which identity opened the session.
- Roles group permissions independently of NodeIds.
- Variable `AccessLevel` advertises whether a client may read/write the Value for that identity's
  server-side context; it is not a password and not a role database.
- Service permissions decide whether AddNodes, DeleteNodes, Call and HistoryRead are allowed.

`Identity`, `Role` and `Capability` model the application policy explicitly. `RoleAuthorizer`
returns an `AuthorizationDecision` with identity, capability, allowed and reason; it never treats
an unknown role as a prefix match or permits an anonymous identity to inherit privileged grants.

## 2. AccessLevel is not authorization

The demo `Setpoint` publishes `CurrentRead|CurrentWrite` in both masks, and this asyncua server
therefore allows an anonymous Value write; a role is not checked for that service in this
implementation. The same anonymous session is denied AddNodes because node management is explicitly
Admin-only. The demo's `admin` user can author nodes even though no Variable access bit is involved.
These are not contradictions: one contract is on the Variable Value service, another on node
management, and a real server may enforce them differently.

The server must still enforce both layers. Client-side role checks improve UX and produce audit
logs, but they do not replace server-side authorization.

```python
auth = RoleAuthorizer((VIEWER, OPERATOR, ENGINEER))
decision = auth.authorize(Identity("monitor", ("viewer",)), Capability.MANAGE_NODES)
assert not decision.allowed
```

## 3. Tutorial shortcut, then production requirement

asyncua's default demo manager assigns `admin` to `UserRole.Admin` and this tutorial uses it only to
exercise AddNodes. Production deployments must replace that shortcut with real user/certificate
mapping, deny unknown roles, and log decisions. Do not put role names in a client-provided browse
path or let a user choose their own capability set.

## 4. Run and verify

```console
uv run python examples/ch26_users_roles_permissions.py
```

In UaExpert or Prosys connect anonymously, read a writable Variable and attempt the write; then
connect as the configured user and repeat. Compare the service result with the node's AccessLevel.
The UI should not imply that a writable bit overrides session authorization.

## 5. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Equating `UserAccessLevel` with authentication | anonymous and authenticated sessions appear interchangeable | inspect identity token and server policy |
| Trusting a client-side role decision | a direct client bypasses the UI and reaches the server | enforce the policy server-side too |
| Giving a role unknown-but-similar spelling | access is accidentally inherited or inconsistent | fail closed on unknown roles |

**Exercise:** Add a role with Read but no ManageNodes, then compare the local `AuthorizationDecision`
with the server's AddNodes result. Success means the application can explain the denial before the
wire request, while the server still remains the final authority.

## 6. What's next

Chapter 27 carries certificates, identities and endpoint policies into deployment configuration:
ports, hostnames, containers and network trust boundaries.
