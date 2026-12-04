"""OPC UA deployment endpoint review (Chapter 27)."""

from __future__ import annotations

import dataclasses
from enum import StrEnum
from typing import Any
from urllib.parse import urlsplit

MAX_TCP_PORT = 65535

class DeploymentSeverity(StrEnum):
    """Review severity for a deployability issue."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


@dataclasses.dataclass(frozen=True, slots=True)
class DeploymentFinding:
    """One actionable deployment claim."""

    severity: DeploymentSeverity
    message: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe finding."""
        return {"severity": self.severity.value, "message": self.message}


@dataclasses.dataclass(frozen=True, slots=True)
class DeploymentReview:
    """Review of binding, announcement and network-external reachability."""

    bind_host: str
    advertised_url: str
    findings: tuple[DeploymentFinding, ...]

    @property
    def deployable(self) -> bool:
        """No error-level contradiction exists."""
        return not any(finding.severity is DeploymentSeverity.ERROR for finding in self.findings)

    def summary_line(self) -> str:
        """One line for CI/deployment logs."""
        errors = sum(item.severity is DeploymentSeverity.ERROR for item in self.findings)
        warnings = sum(item.severity is DeploymentSeverity.WARNING for item in self.findings)
        verdict = "deployable" if self.deployable else "blocked"
        return f"deployment {verdict}: {errors} error(s), {warnings} warning(s)"

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe review."""
        return {
            "bind_host": self.bind_host,
            "advertised_url": self.advertised_url,
            "deployable": self.deployable,
            "findings": [finding.as_dict() for finding in self.findings],
        }


def review_deployment(
    *,
    bind_host: str,
    advertised_url: str,
    inside_container: bool = False,
    proxy: bool = False,
) -> DeploymentReview:
    """Review an endpoint before a deployment opens a port or rewrites a URL."""
    parsed = urlsplit(advertised_url)
    findings: list[DeploymentFinding] = []
    try:
        port = parsed.port
    except ValueError:
        port = None
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR, "advertised port is not a valid TCP port"
            )
        )
    if parsed.scheme != "opc.tcp":
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                f"advertised URL scheme {parsed.scheme!r} is not opc.tcp for this server",
            )
        )
    if parsed.hostname is None or port is None:
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                "advertised URL must contain a hostname and explicit port",
            )
        )
    if port is not None and not 1 <= port <= MAX_TCP_PORT:
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                f"advertised port {port} is outside 1..65535",
            )
        )
    if inside_container and bind_host not in ("0.0.0.0", "::"):
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                f"container bind_host {bind_host!r} is not a wildcard; "
                "the forwarded port cannot reach it",
            )
        )
    if inside_container and parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                "container advertised host is loopback and cannot be reached by outside clients",
            )
        )
    if parsed.hostname in ("0.0.0.0", "::"):
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.ERROR,
                "wildcard bind addresses must not be advertised as client destinations",
            )
        )
    if proxy and bind_host not in ("127.0.0.1", "::1", "localhost"):
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.WARNING,
                "proxy mode usually binds the upstream server to loopback",
            )
        )
    if not proxy and parsed.hostname in ("localhost", "127.0.0.1", "::1"):
        findings.append(
            DeploymentFinding(
                DeploymentSeverity.WARNING,
                "loopback advertisement is local-only; remote clients will dial themselves",
            )
        )
    return DeploymentReview(bind_host, advertised_url, tuple(findings))


__all__ = [
    "DeploymentFinding",
    "DeploymentReview",
    "DeploymentSeverity",
    "review_deployment",
]
