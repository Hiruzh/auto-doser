from fastapi import FastAPI
from fastapi.testclient import TestClient

from auto_doser.api.dependencies import (
    get_coordinator,
    get_pump_service,
)
from auto_doser.api.errors import register_exception_handlers
from auto_doser.api.routes.pumps import router as pumps_router
from auto_doser.application.dosing import DoseRequest
from auto_doser.domain.pump import Pump
from auto_doser.exceptions import PumpNotFoundError


class FakePumpService:
    def __init__(
        self,
        pumps: list[Pump] | None = None,
    ) -> None:
        self._pumps = {
            pump.id: pump
            for pump in pumps or []
        }
        self._next_id = 1

        if self._pumps:
            self._next_id = max(
                pump_id
                for pump_id in self._pumps
                if pump_id is not None
            ) + 1

    def get_all(self) -> list[Pump]:
        return list(self._pumps.values())

    def get_pump(self, pump_id: int) -> Pump:
        try:
            return self._pumps[pump_id]
        except KeyError as error:
            raise PumpNotFoundError(
                f"Could not find pump with id {pump_id}"
            ) from error

    def add_pump(self, pump: Pump) -> Pump:
        saved_pump = Pump(
            id=self._next_id,
            name=pump.name,
            gpio_pin=pump.gpio_pin,
            pwm_duty_cycle=pump.pwm_duty_cycle,
            calibration_ml_per_second=(
                pump.calibration_ml_per_second
            ),
            is_active=pump.is_active,
        )

        self._pumps[self._next_id] = saved_pump
        self._next_id += 1

        return saved_pump

    def update_pump(self, pump: Pump) -> Pump:
        if pump.id is None:
            raise ValueError("Pump must have an ID.")

        existing = self.get_pump(pump.id)

        updated_pump = Pump(
            id=pump.id,
            name=pump.name,
            gpio_pin=pump.gpio_pin,
            pwm_duty_cycle=pump.pwm_duty_cycle,
            calibration_ml_per_second=(
                existing.calibration_ml_per_second
            ),
            is_active=pump.is_active,
        )

        self._pumps[pump.id] = updated_pump

        return updated_pump

    def delete_pump(self, pump_id: int) -> None:
        if pump_id not in self._pumps:
            raise PumpNotFoundError(
                f"Could not find pump with id {pump_id}"
            )

        del self._pumps[pump_id]


class FakeCoordinator:
    def __init__(self) -> None:
        self.submitted_doses: list[DoseRequest] = []

    async def submit_dose(
        self,
        request: DoseRequest,
    ) -> None:
        self.submitted_doses.append(request)


def create_test_client(
    pump_service: FakePumpService,
    coordinator: FakeCoordinator | None = None,
) -> TestClient:
    app = FastAPI()

    app.include_router(pumps_router)
    register_exception_handlers(app)

    app.dependency_overrides[get_pump_service] = (
        lambda: pump_service
    )

    if coordinator is not None:
        app.dependency_overrides[get_coordinator] = (
            lambda: coordinator
        )

    return TestClient(app)


def create_test_pump() -> Pump:
    return Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5,
        is_active=True,
    )


def test_get_pumps_returns_all_pumps() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    client = create_test_client(service)

    response = client.get("/api/v1/pumps")

    assert response.status_code == 200
    assert response.json() == [
        {
            "id": 1,
            "name": "Test pump",
            "gpio_pin": 17,
            "pwm_duty_cycle": 0.3,
            "calibration_ml_per_second": 0.5,
            "is_active": True,
        }
    ]


def test_get_pump_returns_requested_pump() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    client = create_test_client(service)

    response = client.get(
        "/api/v1/pumps/1"
    )

    assert response.status_code == 200
    assert response.json()["id"] == 1
    assert response.json()["name"] == "Test pump"


def test_get_missing_pump_returns_404() -> None:
    service = FakePumpService()
    client = create_test_client(service)

    response = client.get(
        "/api/v1/pumps/999"
    )

    assert response.status_code == 404
    assert response.json() == {
        "detail": "Could not find pump with id 999"
    }


def test_create_pump() -> None:
    service = FakePumpService()
    client = create_test_client(service)

    response = client.post(
        "/api/v1/pumps",
        json={
            "name": "Calcium",
            "gpio_pin": 17,
            "pwm_duty_cycle": 0.3,
            "is_active": True,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"] == 1
    assert body["name"] == "Calcium"
    assert body["gpio_pin"] == 17
    assert body["pwm_duty_cycle"] == 0.3
    assert body["calibration_ml_per_second"] is None
    assert body["is_active"] is True


def test_create_pump_rejects_invalid_pwm() -> None:
    service = FakePumpService()
    client = create_test_client(service)

    response = client.post(
        "/api/v1/pumps",
        json={
            "name": "Calcium",
            "gpio_pin": 17,
            "pwm_duty_cycle": 1.5,
            "is_active": True,
        },
    )

    assert response.status_code == 422


def test_update_pump() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    client = create_test_client(service)

    response = client.put(
        "/api/v1/pumps/1",
        json={
            "name": "Updated pump",
            "gpio_pin": 22,
            "pwm_duty_cycle": 0.4,
            "is_active": False,
        },
    )

    assert response.status_code == 200

    body = response.json()

    assert body["id"] == 1
    assert body["name"] == "Updated pump"
    assert body["gpio_pin"] == 22
    assert body["pwm_duty_cycle"] == 0.4
    assert body["is_active"] is False

    # Normal pump updates must never overwrite calibration.
    assert body["calibration_ml_per_second"] == 0.5


def test_delete_pump() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    client = create_test_client(service)

    response = client.delete(
        "/api/v1/pumps/1"
    )

    assert response.status_code == 200

    try:
        service.get_pump(1)
    except PumpNotFoundError:
        pass
    else:
        raise AssertionError(
            "Pump was not deleted."
        )


def test_manual_dose_is_submitted_to_coordinator() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    coordinator = FakeCoordinator()

    client = create_test_client(
        service,
        coordinator,
    )

    response = client.post(
        "/api/v1/pumps/1/dose",
        json={
            "volume_ml": 5.0,
        },
    )

    assert response.status_code == 202

    assert coordinator.submitted_doses == [
        DoseRequest(
            pump_id=1,
            volume_ml=5.0,
        )
    ]


def test_manual_dose_rejects_zero_volume() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    coordinator = FakeCoordinator()

    client = create_test_client(
        service,
        coordinator,
    )

    response = client.post(
        "/api/v1/pumps/1/dose",
        json={
            "volume_ml": 0,
        },
    )

    assert response.status_code == 422
    assert coordinator.submitted_doses == []


def test_manual_dose_rejects_negative_volume() -> None:
    service = FakePumpService(
        [create_test_pump()]
    )
    coordinator = FakeCoordinator()

    client = create_test_client(
        service,
        coordinator,
    )

    response = client.post(
        "/api/v1/pumps/1/dose",
        json={
            "volume_ml": -1.0,
        },
    )

    assert response.status_code == 422
    assert coordinator.submitted_doses == []