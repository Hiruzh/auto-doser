from auto_doser.api.app import FRONTEND_DIST, app


def test_main_app_registers_calibration_routes() -> None:
    paths = app.openapi()["paths"]

    assert "/api/v1/calibration/start/{pump_id}" in paths
    assert "/api/v1/calibration/stop" in paths
    assert "/api/v1/calibration/complete" in paths


def test_frontend_distribution_path_targets_repository_frontend() -> None:
    assert FRONTEND_DIST.parts[-2:] == ("frontend", "dist")
