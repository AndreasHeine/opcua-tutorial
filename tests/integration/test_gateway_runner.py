"""Capstone integration: configuration to subscriptions to buffer to clean shutdown."""

from pathlib import Path

from opcua_toolkit import DemoServer, DemoServerConfig, load_gateway


async def test_gateway_runs_existing_building_blocks_end_to_end(tmp_path: Path) -> None:
    server = DemoServer(DemoServerConfig(port=0, simulate=True, simulation_interval=0.05))
    await server.start()
    try:
        config_path = Path(__file__).parents[2] / "examples" / "gateway.yaml"
        gateway = await load_gateway(config_path, endpoint=server.endpoint)
        report = await gateway.run_for(0.8)
        assert len(report.resolved_tags) == 2
        assert report.subscription_items == 2
        assert report.notifications_buffered > 0
        assert report.supervisor_state in ("connected and healthy", "disconnected (not probed)")
        assert [row["target"] for row in report.lifecycle] == [
            "starting",
            "connected",
            "model_ready",
            "subscribing",
            "running",
            "stopping",
            "stopped",
        ]
        assert gateway.buffer.stats.depth == gateway.buffer.stats.accepted
    finally:
        await server.stop()
