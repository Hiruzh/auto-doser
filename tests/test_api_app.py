from auto_doser.api.app import app


def test_main_app_registers_calibration_routes() -> None:
    paths = app.openapi()["paths"]

    assert "/api/v1/calibration/start/{pump_id}" in paths
    assert "/api/v1/calibration/stop" in paths
    assert "/api/v1/calibration/complete" in paths
