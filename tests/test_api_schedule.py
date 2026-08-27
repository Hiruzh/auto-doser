from datetime import time

from fastapi import FastAPI
from fastapi.testclient import TestClient

from auto_doser.api.dependencies import (
    get_schedule_service,
    get_scheduler,
)
from auto_doser.api.errors import register_exception_handlers
from auto_doser.api.routes.pumps import router as pumps_router
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import (
    PumpNotCalibratedError,
    ScheduleNotFoundError,
)


class FakeScheduleService:
    def __init__(
        self,
        schedule: DoseSchedule | None = None,
    ) -> None:
        self.schedule = schedule
        self.set_calls: list[DoseSchedule] = []
        self.delete_calls: list[int] = []
        self.set_error: Exception | None = None
        self.delete_error: Exception | None = None

    def get_for_pump(
        self,
        pump_id: int,
    ) -> DoseSchedule | None:
        if (
            self.schedule is None
            or self.schedule.pump_id != pump_id
        ):
            return None

        return self.schedule

    def set_for_pump(
        self,
        schedule: DoseSchedule,
    ) -> DoseSchedule:
        self.set_calls.append(schedule)

        if self.set_error is not None:
            raise self.set_error

        saved = DoseSchedule(
            id=1,
            pump_id=schedule.pump_id,
            daily_volume_ml=schedule.daily_volume_ml,
            doses_per_day=schedule.doses_per_day,
            start_time=schedule.start_time,
            is_active=schedule.is_active,
        )

        self.schedule = saved

        return saved

    def delete_for_pump(
        self,
        pump_id: int,
    ) -> None:
        self.delete_calls.append(pump_id)

        if self.delete_error is not None:
            raise self.delete_error

        self.schedule = None


class FakeScheduler:
    def __init__(self) -> None:
        self.schedules_changed_calls = 0

    def schedules_changed(self) -> None:
        self.schedules_changed_calls += 1


def create_test_client(
    service: FakeScheduleService,
    scheduler: FakeScheduler,
) -> TestClient:
    app = FastAPI()

    app.include_router(pumps_router)
    register_exception_handlers(app)

    app.dependency_overrides[get_schedule_service] = (
        lambda: service
    )

    app.dependency_overrides[get_scheduler] = (
        lambda: scheduler
    )

    return TestClient(app)


def create_schedule() -> DoseSchedule:
    return DoseSchedule(
        id=1,
        pump_id=1,
        daily_volume_ml=10.0,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )


def test_get_schedule_for_pump() -> None:
    service = FakeScheduleService(
        create_schedule()
    )
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.get(
        "/api/v1/pumps/1/schedule"
    )

    assert response.status_code == 200

    assert response.json() == {
        "daily_volume_ml": 10.0,
        "doses_per_day": 4,
        "start_time": "12:00:00",
        "is_active": True,
    }


def test_get_missing_schedule_returns_404() -> None:
    service = FakeScheduleService()
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.get(
        "/api/v1/pumps/1/schedule"
    )

    assert response.status_code == 404


def test_put_schedule_creates_or_updates_schedule() -> None:
    service = FakeScheduleService()
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.put(
        "/api/v1/pumps/1/schedule",
        json={
            "daily_volume_ml": 20.0,
            "doses_per_day": 4,
            "start_time": "08:00",
            "is_active": True,
        },
    )

    assert response.status_code == 200

    assert len(service.set_calls) == 1

    submitted_schedule = service.set_calls[0]

    assert submitted_schedule.pump_id == 1
    assert submitted_schedule.daily_volume_ml == 20.0
    assert submitted_schedule.doses_per_day == 4
    assert submitted_schedule.start_time == time(8, 0)
    assert submitted_schedule.is_active is True

    assert scheduler.schedules_changed_calls == 1


def test_put_schedule_returns_saved_schedule() -> None:
    service = FakeScheduleService()
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.put(
        "/api/v1/pumps/1/schedule",
        json={
            "daily_volume_ml": 12.0,
            "doses_per_day": 3,
            "start_time": "09:30",
            "is_active": False,
        },
    )

    assert response.status_code == 200

    assert response.json() == {
        "daily_volume_ml": 12.0,
        "doses_per_day": 3,
        "start_time": "09:30:00",
        "is_active": False,
    }


def test_put_schedule_for_uncalibrated_pump_returns_409() -> None:
    service = FakeScheduleService()
    service.set_error = PumpNotCalibratedError(
        "Pump 1 must be calibrated before configuring a schedule."
    )

    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.put(
        "/api/v1/pumps/1/schedule",
        json={
            "daily_volume_ml": 10.0,
            "doses_per_day": 4,
            "start_time": "08:00",
            "is_active": True,
        },
    )

    assert response.status_code == 409

    # Failed change must NOT wake the Scheduler.
    assert scheduler.schedules_changed_calls == 0


def test_put_schedule_rejects_zero_daily_volume() -> None:
    service = FakeScheduleService()
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.put(
        "/api/v1/pumps/1/schedule",
        json={
            "daily_volume_ml": 0,
            "doses_per_day": 4,
            "start_time": "08:00",
            "is_active": True,
        },
    )

    assert response.status_code == 422
    assert service.set_calls == []
    assert scheduler.schedules_changed_calls == 0


def test_put_schedule_rejects_zero_doses_per_day() -> None:
    service = FakeScheduleService()
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.put(
        "/api/v1/pumps/1/schedule",
        json={
            "daily_volume_ml": 10.0,
            "doses_per_day": 0,
            "start_time": "08:00",
            "is_active": True,
        },
    )

    assert response.status_code == 422
    assert service.set_calls == []
    assert scheduler.schedules_changed_calls == 0


def test_delete_schedule() -> None:
    service = FakeScheduleService(
        create_schedule()
    )
    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.delete(
        "/api/v1/pumps/1/schedule"
    )

    assert response.status_code == 200
    assert service.delete_calls == [1]
    assert scheduler.schedules_changed_calls == 1


def test_delete_missing_schedule_returns_404() -> None:
    service = FakeScheduleService()
    service.delete_error = ScheduleNotFoundError(
        "Could not find schedule for pump 1"
    )

    scheduler = FakeScheduler()

    client = create_test_client(
        service,
        scheduler,
    )

    response = client.delete(
        "/api/v1/pumps/1/schedule"
    )

    assert response.status_code == 404

    # Again: failed mutation must not wake Scheduler.
    assert scheduler.schedules_changed_calls == 0