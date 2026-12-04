"""Chapter 25 endpoint negotiation remains explicit for the unsecured demo."""

from opcua_toolkit import ClientSettings, EndpointDiscovery


async def test_demo_endpoint_exposes_policy_mode_uri_and_certificate_absence(demo_server) -> None:
    settings = ClientSettings(endpoint_url=demo_server.endpoint)
    endpoints = await EndpointDiscovery(settings).list_endpoints()
    endpoint = endpoints[0]
    assert endpoint.is_unsecured
    assert endpoint.application_uri == "urn:freeopcua:python:server"
    assert not endpoint.has_server_certificate
