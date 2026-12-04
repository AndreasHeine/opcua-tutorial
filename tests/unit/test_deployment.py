"""Chapter 27 deployment endpoint review."""

import pytest

from opcua_toolkit import DeploymentSeverity, review_deployment


def test_container_must_bind_wildcard_and_advertise_external_hostname() -> None:
    review = review_deployment(
        bind_host="127.0.0.1",
        advertised_url="opc.tcp://localhost:4840",
        inside_container=True,
    )
    assert not review.deployable
    errors = [
        finding
        for finding in review.findings
        if finding.severity is DeploymentSeverity.ERROR
    ]
    assert len(errors) == 2


def test_wildcard_is_valid_bind_but_never_advertisement() -> None:
    review = review_deployment(
        bind_host="0.0.0.0", advertised_url="opc.tcp://0.0.0.0:4840"
    )
    assert not review.deployable


def test_local_demo_loopback_is_warning_not_invalid() -> None:
    review = review_deployment(
        bind_host="127.0.0.1", advertised_url="opc.tcp://127.0.0.1:4840"
    )
    assert review.deployable
    assert all(finding.severity is DeploymentSeverity.WARNING for finding in review.findings)


@pytest.mark.parametrize("url", ["opc.tcp://host", "https://host:4840", "opc.tcp://host:99999"])
def test_bad_scheme_or_port_is_error(url: str) -> None:
    assert not review_deployment(bind_host="0.0.0.0", advertised_url=url).deployable
