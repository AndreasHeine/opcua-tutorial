# Chapter 25 - Policies, certificates and trust

*Part 7 · status: built and tested · example: `examples/ch25_security_certificates.py` · tests:
`tests/unit/test_certificates.py`, `tests/integration/test_certificates.py`*

## 1. Security is a negotiation tuple

An OPC UA endpoint is a combination of URL/transport, SecurityPolicy, MessageSecurityMode, token
types and server identity. `GetEndpoints` is the authority for that combination. A client that
merely changes `SignAndEncrypt` in a config may be selecting a tuple the server never offered.

`EndpointDiscovery` already normalizes policy/mode and rejects unsupported selections. Chapter 25
adds the identity half: `CertificateIdentity` exposes subject, issuer, SAN URIs, SAN DNS names and
SHA-256 fingerprint. A policy is cryptography; trust in the peer is a separate decision.

## 2. Trust means fingerprint plus ApplicationURI

`verify_endpoint_certificate` requires both:

1. the presented certificate fingerprint equals the configured trusted certificate;
2. the endpoint's ApplicationURI appears in that certificate's SubjectAlternativeName URI list.

A matching URI alone is not a trust chain. A fingerprint trust decision alone is not proof that the
endpoint announces the identity named by that certificate. Both are required, and an unsecured
endpoint is explicitly not represented as certificate-authenticated.

```python
identity = read_certificate(Path("server.pem"))
decision = verify_endpoint_certificate(endpoint, trusted.pem, presented.pem)
if not decision.trusted:
    refuse(decision.reason)
```

The parser accepts PEM or DER and reports a typed `SecurityConfigurationError` for invalid data.
It does not silently create a trust store, ignore hostname checks, or mark a self-signed
certificate as trusted because it parses successfully.

## 3. Run and verify

```console
uv run python examples/ch25_security_certificates.py --endpoint opc.tcp://127.0.0.1:4840
uv run python examples/ch25_security_certificates.py --certificate path/to/server.pem
```

The demo server intentionally remains unsecured and publishes no certificate; that is a teaching
boundary, not a production recommendation. In UaExpert or Prosys inspect the endpoint list and
certificate ApplicationURI. A secured connection must fail when the certificate is untrusted or
the URI differs, even if TLS/cryptographic setup otherwise succeeds.

Chapter 26 separates authenticated identity from roles/permissions. A trusted server certificate
proves server identity; it says nothing about which user may call a method or write a Variable.
