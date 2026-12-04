# Chapter 25 - Policies, certificates and trust

*Part 7 · status: built and tested · example: `examples/ch25_security_certificates.py` · tests:
`tests/unit/test_certificates.py`, `tests/integration/test_certificates.py`*

## 1. Security is a negotiation tuple

**Learning goal:** Treat policy/mode selection, server identity and trust material as three linked
but separate checks before opening an authenticated session.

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
uv run python examples/ch25_security_certificates.py --demo
uv run python examples/ch25_security_certificates.py --endpoint opc.tcp://127.0.0.1:4840
uv run python examples/ch25_security_certificates.py --certificate path/to/server.pem
```

The demo server intentionally remains unsecured and publishes no certificate; that is a teaching
boundary, not a production recommendation. In UaExpert or Prosys inspect the endpoint list and
certificate ApplicationURI. A secured connection must fail when the certificate is untrusted or
the URI differs, even if TLS/cryptographic setup otherwise succeeds.

## 4. Common mistakes and learning exercise

| Mistake | Observable symptom | Correction |
| --- | --- | --- |
| Selecting a policy the endpoint did not offer | connection setup fails despite valid files | select from `GetEndpoints` |
| Trusting a parsable self-signed certificate automatically | an unrelated peer becomes trusted | require an explicit fingerprint/trust-store decision |
| Checking only ApplicationURI | an untrusted certificate with a copied URI passes | require both trust and URI agreement |

**Exercise:** Create two certificates with the same ApplicationURI and trust only one. Verify that
the matching fingerprint succeeds and the copied URI alone fails. The demo server intentionally
cannot prove a secured connection; use a secured UaExpert/Prosys endpoint for that final check.

## 5. Review boundary

The example currently proves endpoint discovery and certificate identity, not a secured end-to-end
demo session. That boundary must remain visible until the server publishes a certificate and a
secured endpoint.

## 6. What's next

Chapter 26 separates authenticated identity from roles/permissions. A trusted server certificate
proves server identity; it says nothing about which user may call a method or write a Variable.
