"""End-to-end edge gateway assembly from the tutorial building blocks (capstone)."""

from __future__ import annotations

import asyncio
import contextlib
import dataclasses
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from asyncua import Client, ua

from opcua_toolkit.browse import NamespaceExplorer
from opcua_toolkit.buffer import BufferSettings, NotificationBuffer, buffering_handler
from opcua_toolkit.config import ResolvedConfig, TagSettings, discovery_settings, load_config
from opcua_toolkit.discovery import EndpointDiscovery, ServerProfile
from opcua_toolkit.errors import EndpointNotFoundError
from opcua_toolkit.gateway import EdgeGatewayState, GatewayPhase
from opcua_toolkit.limits import OperationLimits
from opcua_toolkit.resilience import ConnectionSupervisor
from opcua_toolkit.server import AddressSpaceReader
from opcua_toolkit.settings import ClientSettings
from opcua_toolkit.subscriptions import SubscriptionManager


@dataclasses.dataclass(frozen=True, slots=True)
class GatewayRunReport:
    """One bounded gateway run, suitable for the final tutorial chapter and CI."""

    endpoint: str
    resolved_tags: tuple[str, ...]
    subscription_items: int
    notifications_buffered: int
    supervisor_state: str
    lifecycle: tuple[dict[str, Any], ...]

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe capstone evidence."""
        return {
            "endpoint": self.endpoint,
            "resolved_tags": list(self.resolved_tags),
            "subscription_items": self.subscription_items,
            "notifications_buffered": self.notifications_buffered,
            "supervisor_state": self.supervisor_state,
            "lifecycle": list(self.lifecycle),
        }


class EdgeGateway:
    """Coordinate the existing client, discovery, model, subscription and buffer blocks.

    This is deliberately bounded by :meth:`run_for`. It demonstrates assembly and cleanup,
    not a process supervisor, HTTP server or container init system. Those remain deployment
    responsibilities.
    """

    def __init__(
        self,
        config: ResolvedConfig,
        *,
        buffer_settings: BufferSettings | None = None,
    ) -> None:
        self._config = config
        self._state = EdgeGatewayState()
        self._buffer = NotificationBuffer(buffer_settings, name="gateway")
        self._client: Client | None = None
        self._manager: SubscriptionManager | None = None
        self._supervisor: ConnectionSupervisor | None = None
        self._resolved_tags: tuple[str, ...] = ()
        self._subscription_items = 0
        self._supervisor_state = "not started"

    @property
    def state(self) -> EdgeGatewayState:
        """Lifecycle state exposed to the Chapter 30 health contract."""
        return self._state

    @property
    def buffer(self) -> NotificationBuffer:
        """The bounded buffer that subscription notifications enter."""
        return self._buffer

    async def run_for(self, seconds: float) -> GatewayRunReport:
        """Start, collect for a bounded duration, and always shut down in reverse order."""
        if seconds < 0:
            raise ValueError("seconds cannot be negative")
        self._state.transition(GatewayPhase.STARTING, "configuration accepted")
        self._config.require_startable()
        try:
            await self._start()
            if seconds:
                await asyncio.sleep(seconds)
                supervisor = self._supervisor
                if supervisor is not None:
                    self._supervisor_state = supervisor.status.state_text
        finally:
            await self.stop()
        return GatewayRunReport(
            endpoint=self._config.config.client.endpoint_url,
            resolved_tags=self._resolved_tags,
            subscription_items=self._subscription_items,
            notifications_buffered=self._buffer.stats.accepted,
            supervisor_state=self._supervisor_state,
            lifecycle=tuple(item.as_dict() for item in self._state.audit()),
        )

    async def _start(self) -> None:
        settings = self._config.config.client
        client = settings.create_client()
        self._client = client
        await client.connect()
        self._state.transition(GatewayPhase.CONNECTED, "session active")

        profile = await EndpointDiscovery(settings).profile()
        review = self._config.check_server(profile)
        review.require_startable()
        if profile.limits is None:
            raise RuntimeError("the gateway requires a profiled OperationLimits response")
        limits = profile.limits.with_overrides(settings.limits.as_dict())
        reader = AddressSpaceReader(client)
        coverage = await reader.coverage(ua.ObjectIds.BaseObjectType, max_nodes=3_000)
        self._state.mark_model_ready(
            f"server model: {coverage.object_types} object types, "
            f"{coverage.variable_types} variable types"
        )

        resolved = await self._resolve_tags(client, limits, profile, self._config.config.tags)
        self._resolved_tags = tuple(node_id for _, node_id in resolved)
        manager = SubscriptionManager(client, limits=limits, defaults=settings.subscriptions)
        manager.register_handler(buffering_handler(self._buffer), key="capstone")
        await manager.start()
        nodes = [node_id for _, node_id in resolved]
        if nodes:
            await manager.subscribe(nodes, key="capstone")
        self._subscription_items = len(manager.items)
        self._manager = manager
        supervisor = ConnectionSupervisor(
            client,
            subscriptions=(manager,),
            retry=settings.retry,
            poll_interval=self._config.config.supervision.poll_interval,
            limits_overrides=settings.limits,
            silent_probe_limit=self._config.config.supervision.silent_probe_limit,
        )
        await supervisor.start()
        self._supervisor = supervisor
        self._state.transition(GatewayPhase.SUBSCRIBING, f"subscribed {len(nodes)} tag(s)")
        self._state.transition(GatewayPhase.RUNNING, "subscription, model and buffer ready")

    async def _resolve_tags(
        self,
        client: Client,
        limits: OperationLimits,
        profile: ServerProfile,
        tags: Iterable[TagSettings],
    ) -> list[tuple[str, str]]:
        explorer = NamespaceExplorer(client, limits=limits)
        resolved: list[tuple[str, str]] = []
        for tag in tags:
            if not tag.monitored:
                continue
            if tag.node_id is not None:
                resolved.append((tag.name, tag.node_id))
                continue
            if tag.path is None:
                continue
            parts = tag.path.split("/")
            try:
                namespace_index = profile.namespace_index_of("opcua-tutorial:demo")
            except EndpointNotFoundError:
                namespace_index = profile.application_namespace_index
            found = await explorer.resolve_path_with_translate(
                parts, namespace_index=namespace_index
            )
            resolved.append((tag.name, found.node_id_text))
        return resolved

    async def stop(self) -> None:
        """Stop in dependency order: supervisor, subscription, client."""
        if self._state.phase is GatewayPhase.STOPPED:
            return
        if self._state.phase not in (GatewayPhase.STOPPING, GatewayPhase.STOPPED):
            self._state.transition(GatewayPhase.STOPPING, "bounded run complete")
        supervisor = self._supervisor
        self._supervisor = None
        if supervisor is not None:
            await supervisor.stop()
        manager = self._manager
        self._manager = None
        if manager is not None:
            await manager.stop()
        client = self._client
        self._client = None
        if client is not None:
            with contextlib.suppress(Exception):
                await client.disconnect()
        self._state.transition(GatewayPhase.STOPPED, "resources released")


async def load_gateway(path: Path, *, endpoint: str) -> EdgeGateway:
    """Load, derive and review one tutorial gateway configuration."""
    settings = ClientSettings(endpoint_url=endpoint)
    profile = await EndpointDiscovery(settings).profile()
    resolved = load_config(
        path,
        environ={},
        derived=discovery_settings(profile),
        derived_source="capstone endpoint discovery",
    )
    resolved.require_startable()
    resolved.check_server(profile).require_startable()
    return EdgeGateway(resolved)


__all__ = ["EdgeGateway", "GatewayRunReport", "load_gateway"]
