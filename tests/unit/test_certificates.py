"""Chapter 25 certificate identity and endpoint trust decisions."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID

from opcua_toolkit import (
    EndpointInfo,
    SecurityConfigurationError,
    read_certificate,
    verify_endpoint_certificate,
)


def make_certificate(path: Path, application_uri: str) -> Path:
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "opcua-tutorial")])
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.now(UTC) - timedelta(days=1))
        .not_valid_after(datetime.now(UTC) + timedelta(days=30))
        .add_extension(
            x509.SubjectAlternativeName(
                [x509.UniformResourceIdentifier(application_uri), x509.DNSName("localhost")]
            ),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )
    path.write_bytes(cert.public_bytes(serialization.Encoding.PEM))
    return path


def endpoint(uri: str, *, secured: bool = True) -> EndpointInfo:
    return EndpointInfo(
        endpoint_url="opc.tcp://localhost:4840",
        security_policy="http://opcfoundation.org/UA/SecurityPolicy#Basic256Sha256"
        if secured
        else "http://opcfoundation.org/UA/SecurityPolicy#None",
        security_mode="SignAndEncrypt" if secured else "None",
        security_level=1,
        user_identities=("Anonymous",),
        transport_profile="http://opcfoundation.org/UA-Profile/Transport/uatcp-uasc-uabinary",
        has_server_certificate=secured,
        application_uri=uri,
    )


def test_certificate_reports_uri_dns_and_sha256(tmp_path: Path) -> None:
    certificate = make_certificate(tmp_path / "server.pem", "urn:test:server")
    identity = read_certificate(certificate)
    assert identity.application_uris == ("urn:test:server",)
    assert identity.dns_names == ("localhost",)
    assert len(identity.sha256) == 64


def test_trust_requires_fingerprint_and_uri_agreement(tmp_path: Path) -> None:
    certificate = make_certificate(tmp_path / "server.pem", "urn:test:server")
    assert verify_endpoint_certificate(
        endpoint("urn:test:server"), certificate, certificate
    ).trusted
    decision = verify_endpoint_certificate(endpoint("urn:test:other"), certificate, certificate)
    assert not decision.trusted
    assert "ApplicationURI" in decision.reason


def test_different_certificate_is_not_trusted(tmp_path: Path) -> None:
    trusted = make_certificate(tmp_path / "trusted.pem", "urn:test:server")
    presented = make_certificate(tmp_path / "presented.pem", "urn:test:server")
    assert not verify_endpoint_certificate(endpoint("urn:test:server"), trusted, presented).trusted


def test_invalid_certificate_is_a_typed_error(tmp_path: Path) -> None:
    path = tmp_path / "bad.pem"
    path.write_text("not a cert", encoding="utf8")
    with pytest.raises(SecurityConfigurationError, match="not a PEM or DER"):
        read_certificate(path)
