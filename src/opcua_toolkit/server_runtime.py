"""Server-side behaviour and node management (Chapter 18).

Chapter 9 discovers and calls methods. Chapter 16 declares Method nodes. This
module is the missing server-side piece: binding behaviour inside the process
that owns the server, and managing runtime nodes without pretending that a
client session can safely mutate arbitrary server internals.
"""

from __future__ import annotations

import dataclasses
import inspect
from collections.abc import Awaitable, Callable
from typing import Any

from asyncua import Node, Server, ua
from asyncua.common.methods import uamethod

from opcua_toolkit.errors import format_node_id
from opcua_toolkit.nodeids import NodeIdLike, to_nodeid

MethodCallback = Callable[..., Any | Awaitable[Any]]


@dataclasses.dataclass(frozen=True, slots=True)
class MethodCallObservation:
    """One callback invocation observed by the server runtime."""

    method_id: ua.NodeId
    parent_id: ua.NodeId
    input_count: int
    ok: bool = True
    error: str | None = None

    @property
    def method_id_text(self) -> str:
        """Canonical Method NodeId."""
        return format_node_id(self.method_id)

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe callback observation."""
        return {
            "method_id": self.method_id_text,
            "parent_id": format_node_id(self.parent_id),
            "input_count": self.input_count,
            "ok": self.ok,
            "error": self.error,
        }


class ServerMethodRegistry:
    """Bind and observe callbacks on Method nodes owned by an asyncua server."""

    def __init__(self, server: Server) -> None:
        self._server = server
        self._callbacks: dict[str, MethodCallback] = {}
        self._observations: list[MethodCallObservation] = []

    async def bind(
        self,
        method: NodeIdLike | Node,
        callback: MethodCallback,
        *,
        executable: bool = True,
    ) -> str:
        """Register a callback and expose the Method's executable attributes."""
        node = method if isinstance(method, Node) else self._server.get_node(to_nodeid(method))
        if await node.read_node_class() is not ua.NodeClass.Method:
            raise TypeError(f"{format_node_id(node.nodeid)} is not a Method node")
        key = format_node_id(node.nodeid)
        wrapped = self._wrap(node.nodeid, callback)
        session = node.session
        address_space = getattr(session, "aspace", None)
        if address_space is None:
            raise RuntimeError("the Method node is not backed by this server's internal session")
        address_space[node.nodeid].call = wrapped
        self._callbacks[key] = callback
        await node.write_attribute(ua.AttributeIds.Executable, ua.DataValue(executable))
        await node.write_attribute(ua.AttributeIds.UserExecutable, ua.DataValue(executable))
        return key

    def observations(self) -> tuple[MethodCallObservation, ...]:
        """Return callback invocations in server arrival order."""
        return tuple(self._observations)

    def callback_for(self, method: NodeIdLike) -> MethodCallback | None:
        """Return the registered Python callback, mainly for commissioning review."""
        return self._callbacks.get(format_node_id(to_nodeid(method)))

    def _wrap(self, method_id: ua.NodeId, callback: MethodCallback) -> Any:
        async def call(parent_id: ua.NodeId, *values: Any) -> Any:
            try:
                result = callback(parent_id, *values)
                if inspect.isawaitable(result):
                    result = await result
            except Exception as exc:
                self._observations.append(
                    MethodCallObservation(
                        method_id, parent_id, len(values), ok=False, error=str(exc)
                    )
                )
                raise
            self._observations.append(MethodCallObservation(method_id, parent_id, len(values)))
            return result

        return uamethod(call)


@dataclasses.dataclass(frozen=True, slots=True)
class RuntimeNodeSpec:
    """A runtime Variable owned by a :class:`RuntimeNodeManager`."""

    name: str
    data_type: ua.VariantType
    initial: Any
    writable: bool = False
    description: str = ""


class RuntimeNodeManager:
    """Create, reuse and delete a bounded set of runtime nodes under one owner."""

    def __init__(self, parent: Node, *, namespace_index: int) -> None:
        self._parent = parent
        self._index = namespace_index
        self._owned: dict[str, ua.NodeId] = {}

    async def ensure_variable(self, spec: RuntimeNodeSpec) -> Node:
        """Create or reuse one named child Variable and return its Node."""
        for child in await self._parent.get_children():
            browse = await child.read_browse_name()
            if browse.Name == spec.name:
                self._owned[spec.name] = child.nodeid
                return child
        node = await self._parent.add_variable(
            ua.NodeId(f"{self._parent.nodeid.Identifier}.{spec.name}", self._index),
            ua.QualifiedName(spec.name, self._index),
            spec.initial,
            varianttype=spec.data_type,
        )
        if spec.writable:
            await node.set_writable(True)
        if spec.description:
            await node.write_attribute(
                ua.AttributeIds.Description,
                ua.DataValue(ua.LocalizedText(Text=spec.description)),
            )
        self._owned[spec.name] = node.nodeid
        return node

    async def delete(self, name: str) -> bool:
        """Delete a node only if this manager created or adopted it under its parent."""
        node_id = self._owned.get(name)
        if node_id is None:
            return False
        await Node(self._parent.session, node_id).delete(delete_references=True, recursive=True)
        del self._owned[name]
        return True

    def owned_names(self) -> tuple[str, ...]:
        """The names this manager may delete without a client-provided NodeId."""
        return tuple(self._owned)


__all__ = [
    "MethodCallObservation",
    "RuntimeNodeManager",
    "RuntimeNodeSpec",
    "ServerMethodRegistry",
]
