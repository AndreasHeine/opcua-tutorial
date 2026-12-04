"""Chapter 27 verifies the endpoint the demo actually announces."""

from opcua_toolkit import ClientSettings, EndpointDiscovery, review_deployment


async def test_demo_announced_host_matches_its_connectable_endpoint(demo_server) -> None:
    endpoints = await EndpointDiscovery(
        ClientSettings(endpoint_url=demo_server.endpoint)
    ).list_endpoints()
    advertised = endpoints[0].endpoint_url
    review = review_deployment(bind_host="127.0.0.1", advertised_url=advertised)
    assert review.deployable
    assert advertised == demo_server.endpoint
