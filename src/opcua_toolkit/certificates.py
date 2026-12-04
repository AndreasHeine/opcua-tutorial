"""Certificate identity, trust and endpoint agreement checks (Chapter 25)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.x509.oid import ExtensionOID, NameOID

from opcua_toolkit.discovery import EndpointInfo
from opcua_toolkit.errors import SecurityConfigurationError


@dataclasses.dataclass(frozen=True, slots=True)
class CertificateIdentity:
    """The identity material a client can verify before trusting a server."""

    subject: str
    issuer: str
    application_uris: tuple[str, ...]
    dns_names: tuple[str, ...]
    sha256: str

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe certificate report."""
        return {
            "subject": self.subject,
            "issuer": self.issuer,
            "application_uris": list(self.application_uris),
            "dns_names": list(self.dns_names),
            "sha256": self.sha256,
        }


@dataclasses.dataclass(frozen=True, slots=True)
class TrustDecision:
    """One endpoint/certificate trust verdict with reviewable reason."""

    endpoint_url: str
    trusted: bool
    reason: str
    certificate: CertificateIdentity

    def as_dict(self) -> dict[str, Any]:
        """JSON-safe trust decision."""
        return {
            "endpoint_url": self.endpoint_url,
            "trusted": self.trusted,
            "reason": self.reason,
            "certificate": self.certificate.as_dict(),
        }


def read_certificate(path: Path) -> CertificateIdentity:
    """Parse one PEM or DER certificate without accepting chain/trust implications."""
    data = path.read_bytes()
    try:
        cert = x509.load_pem_x509_certificate(data)
    except ValueError:
        try:
            cert = x509.load_der_x509_certificate(data)
        except ValueError as exc:
            raise SecurityConfigurationError(
                f"{path} is not a PEM or DER X.509 certificate"
            ) from exc
    application_uris: tuple[str, ...] = ()
    dns_names: tuple[str, ...] = ()
    try:
        san = cert.extensions.get_extension_for_oid(ExtensionOID.SUBJECT_ALTERNATIVE_NAME).value
        assert isinstance(san, x509.SubjectAlternativeName)
        application_uris = tuple(san.get_values_for_type(x509.UniformResourceIdentifier))
        dns_names = tuple(san.get_values_for_type(x509.DNSName))
    except x509.ExtensionNotFound:
        pass
    common_names = cert.subject.get_attributes_for_oid(NameOID.COMMON_NAME)
    subject = cert.subject.rfc4514_string()
    if not common_names:
        subject = f"{subject} (no CommonName)"
    fingerprint = cert.fingerprint(hashes.SHA256()).hex().upper()
    der = cert.public_bytes(serialization.Encoding.DER)
    if not der:
        raise SecurityConfigurationError(f"certificate {path} encoded to empty DER")
    return CertificateIdentity(
        subject=subject,
        issuer=cert.issuer.rfc4514_string(),
        application_uris=application_uris,
        dns_names=dns_names,
        sha256=fingerprint,
    )


def verify_endpoint_certificate(
    endpoint: EndpointInfo, trusted: Path, certificate: Path
) -> TrustDecision:
    """Require fingerprint trust and exact certificate/endpoint ApplicationURI agreement."""
    endpoint_identity = read_certificate(certificate)
    trusted_identity = read_certificate(trusted)
    if endpoint_identity.sha256 != trusted_identity.sha256:
        return TrustDecision(
            endpoint_url=endpoint.endpoint_url,
            trusted=False,
            reason="presented certificate fingerprint is not the configured trusted certificate",
            certificate=endpoint_identity,
        )
    if endpoint.is_unsecured:
        return TrustDecision(
            endpoint_url=endpoint.endpoint_url,
            trusted=False,
            reason="an unsecured endpoint has no certificate-bound identity to trust",
            certificate=endpoint_identity,
        )
    if endpoint.application_uri not in endpoint_identity.application_uris:
        return TrustDecision(
            endpoint_url=endpoint.endpoint_url,
            trusted=False,
            reason=(
                f"endpoint ApplicationURI {endpoint.application_uri!r} is not present in "
                "the certificate SubjectAlternativeName URI entries"
            ),
            certificate=endpoint_identity,
        )
    return TrustDecision(
        endpoint_url=endpoint.endpoint_url,
        trusted=True,
        reason=(
            "fingerprint trusted and endpoint ApplicationURI present in certificate SAN URI entries"
        ),
        certificate=endpoint_identity,
    )


__all__ = [
    "CertificateIdentity",
    "TrustDecision",
    "read_certificate",
    "verify_endpoint_certificate",
]
