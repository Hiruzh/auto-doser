from fastapi import FastAPI
from fastapi.testclient import TestClient

from auto_doser.api.dependencies import get_coordinator
from auto_doser.api.routes.calibration import router as calibration_router
from auto_doser.application.execution_coordinator import CalibrationRequest


class FakeCoordinator:
    def __init__(self) -> None:
        self.calibration_requests: list[CalibrationRequest] = []
        self.stop_calibration_calls = 0
        self.completed_volumes: list[float] = []

    async def start_calibration_request(
        self,
        request: CalibrationRequest,
    ) -> None:
        self.calibration_requests.append(request)

    def stop_calibration(self) -> None:
        self.stop_calibration_calls += 1

    def complete_calibration(
        self,
        volume_ml: float,
    ) -> None:
        self.completed_volumes.append(volume_ml)


def create_test_client(
    coordinator: FakeCoordinator,
) -> TestClient:
    app = FastAPI()

    app.include_router(calibration_router)

    app.dependency_overrides[get_coordinator] = (
        lambda: coordinator
    )

    return TestClient(app)


def test_start_calibration_submits_request() -> None:
    coordinator = FakeCoordinator()

    with create_test_client(coordinator) as client:
        response = client.post(
            "/api/v1/calibration/start/1"
        )

    assert response.status_code == 202

    assert coordinator.calibration_requests == [
        CalibrationRequest(
            pump_id=1,
        )
    ]


def test_stop_calibration() -> None:
    coordinator = FakeCoordinator()

    with create_test_client(coordinator) as client:
        response = client.post(
            "/api/v1/calibration/stop"
        )

    assert response.status_code == 200
    assert coordinator.stop_calibration_calls == 1


def test_complete_calibration() -> None:
    coordinator = FakeCoordinator()

    with create_test_client(coordinator) as client:
        response = client.post(
            "/api/v1/calibration/complete",
            json={
                "measured_volume_ml": 12.5,
            },
        )

    assert response.status_code == 200

    assert coordinator.completed_volumes == [
        12.5,
    ]


def test_complete_calibration_rejects_zero_volume() -> None:
    coordinator = FakeCoordinator()

    with create_test_client(coordinator) as client:
        response = client.post(
            "/api/v1/calibration/complete",
            json={
                "measured_volume_ml": 0,
            },
        )

    assert response.status_code == 422
    assert coordinator.completed_volumes == []


def test_complete_calibration_rejects_negative_volume() -> None:
    coordinator = FakeCoordinator()

    with create_test_client(coordinator) as client:
        response = client.post(
            "/api/v1/calibration/complete",
            json={
                "measured_volume_ml": -5.0,
            },
        )

    assert response.status_code == 422
    assert coordinator.completed_volumes == []
