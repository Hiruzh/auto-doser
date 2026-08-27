from datetime import time

import pytest

from auto_doser.application.safety import SafetyValidator
from auto_doser.application.schedule_service import ScheduleService
from auto_doser.domain.pump import Pump
from auto_doser.domain.safety import SafetyLimits
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import (
    PumpNotCalibratedError,
    ScheduleNotFoundError,
    UnsafeDoseError,
)
from tests.fakes.fake_pump_repository import FakePumpRepository
from tests.fakes.fake_schedule_repository import FakeScheduleRepository


def create_safety_validator() -> SafetyValidator:
    return SafetyValidator(
        SafetyLimits(
            max_single_dose_ml=20.0,
            max_continuous_runtime_seconds=120.0,
            min_calibration_ml_per_second=0.01,
            max_calibration_ml_per_second=10.0,
            max_daily_volume_ml=100.0,
        )
    )


def create_pump(
    *,
    calibrated: bool = True,
) -> Pump:
    return Pump(
        id=1,
        name="Test pump",
        gpio_pin=17,
        pwm_duty_cycle=0.3,
        calibration_ml_per_second=0.5 if calibrated else None,
        is_active=True,
    )


def create_schedule(
    *,
    daily_volume_ml: float = 10.0,
) -> DoseSchedule:
    return DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=daily_volume_ml,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )


def create_service(
    *,
    calibrated: bool = True,
    schedule_repository: FakeScheduleRepository | None = None,
) -> tuple[
    ScheduleService,
    FakeScheduleRepository,
]:
    repository = schedule_repository or FakeScheduleRepository()
    pump_repository = FakePumpRepository(
        [create_pump(calibrated=calibrated)]
    )

    service = ScheduleService(
        schedule_repository=repository,
        pump_repository=pump_repository,
        safety_validator=create_safety_validator(),
    )

    return service, repository


def test_create_valid_schedule_saves_schedule() -> None:
    repository = FakeScheduleRepository()
    service, _ = create_service(
        schedule_repository=repository,
    )

    schedule = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=50.0,
        doses_per_day=4,
        start_time=__import__("datetime").time(12, 0),
        is_active=True,
    )

    saved_schedule = service.create(schedule)

    assert saved_schedule.pump_id == 1
    assert saved_schedule.daily_volume_ml == 50.0
    assert repository.get_all() == [saved_schedule]


def test_create_schedule_above_daily_limit_is_rejected() -> None:
    repository = FakeScheduleRepository()
    service, _ = create_service(
        schedule_repository=repository,
    )

    schedule = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=101.0,
        doses_per_day=4,
        start_time=__import__("datetime").time(12, 0),
        is_active=True,
    )

    with pytest.raises(
        UnsafeDoseError,
        match="Daily volume",
    ):
        service.create(schedule)

    assert repository.get_all() == []


def test_create_schedule_at_daily_limit_is_allowed() -> None:
    repository = FakeScheduleRepository()
    service, _ = create_service(
        schedule_repository=repository,
    )

    schedule = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=100.0,
        doses_per_day=4,
        start_time=__import__("datetime").time(12, 0),
        is_active=True,
    )

    saved_schedule = service.create(schedule)

    assert saved_schedule.daily_volume_ml == 100.0
    assert repository.get_all() == [saved_schedule]


def test_update_valid_schedule_updates_schedule() -> None:
    repository = FakeScheduleRepository()

    existing_schedule = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=50.0,
            doses_per_day=4,
            start_time=__import__("datetime").time(12, 0),
            is_active=True,
        )
    )

    service, _ = create_service(
        schedule_repository=repository,
    )

    existing_schedule.daily_volume_ml = 75.0

    updated_schedule = service.update(existing_schedule)

    assert updated_schedule.daily_volume_ml == 75.0
    assert repository.get_by_id(
        updated_schedule.id
    ).daily_volume_ml == 75.0


def test_update_schedule_above_daily_limit_is_rejected() -> None:
    repository = FakeScheduleRepository()

    existing_schedule = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=50.0,
            doses_per_day=4,
            start_time=__import__("datetime").time(12, 0),
            is_active=True,
        )
    )

    service, _ = create_service(
        schedule_repository=repository,
    )

    existing_schedule.daily_volume_ml = 101.0

    with pytest.raises(
        UnsafeDoseError,
        match="Daily volume",
    ):
        service.update(existing_schedule)

    persisted_schedule = repository.get_by_id(
        existing_schedule.id
    )

    assert persisted_schedule.daily_volume_ml == 50.0


def test_delete_schedule_deletes_schedule() -> None:
    repository = FakeScheduleRepository()

    saved_schedule = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=50.0,
            doses_per_day=4,
            start_time=__import__("datetime").time(12, 0),
            is_active=True,
        )
    )

    service, _ = create_service(
        schedule_repository=repository,
    )

    assert saved_schedule.id is not None

    service.delete(saved_schedule.id)

    assert repository.get_all() == []


def test_get_all_returns_schedules() -> None:
    repository = FakeScheduleRepository()

    saved_schedule = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=50.0,
            doses_per_day=4,
            start_time=__import__("datetime").time(12, 0),
            is_active=True,
        )
    )

    service, _ = create_service(
        schedule_repository=repository,
    )

    assert service.get_all() == [saved_schedule]

def test_get_for_pump_returns_schedule() -> None:
    service, repository = create_service()

    saved_schedule = repository.save(
        create_schedule()
    )

    result = service.get_for_pump(1)

    assert result == saved_schedule


def test_get_for_pump_returns_none_when_schedule_does_not_exist() -> None:
    service, _ = create_service()

    result = service.get_for_pump(1)

    assert result is None


def test_set_for_pump_creates_schedule_when_none_exists() -> None:
    service, repository = create_service()

    result = service.set_for_pump(
        create_schedule()
    )

    assert result.id is not None
    assert result.pump_id == 1
    assert result.daily_volume_ml == 10.0

    persisted = repository.get_by_pump_id(1)

    assert persisted is not None
    assert persisted.id == result.id


def test_set_for_pump_updates_existing_schedule() -> None:
    service, repository = create_service()

    original = service.set_for_pump(
        create_schedule(
            daily_volume_ml=10.0,
        )
    )

    updated = service.set_for_pump(
        create_schedule(
            daily_volume_ml=20.0,
        )
    )

    assert updated.id == original.id
    assert updated.daily_volume_ml == 20.0

    schedules = repository.get_all()

    assert len(schedules) == 1
    assert schedules[0].id == original.id
    assert schedules[0].daily_volume_ml == 20.0


def test_set_for_pump_rejects_uncalibrated_pump() -> None:
    service, repository = create_service(
        calibrated=False
    )

    with pytest.raises(
        PumpNotCalibratedError,
    ):
        service.set_for_pump(
            create_schedule()
        )

    assert repository.get_all() == []


def test_set_for_pump_rejects_schedule_above_daily_limit() -> None:
    service, repository = create_service()

    with pytest.raises(
        UnsafeDoseError,
        match="Daily volume",
    ):
        service.set_for_pump(
            create_schedule(
                daily_volume_ml=101.0,
            )
        )

    assert repository.get_all() == []


def test_failed_update_does_not_change_existing_schedule() -> None:
    service, repository = create_service()

    original = service.set_for_pump(
        create_schedule(
            daily_volume_ml=10.0,
        )
    )

    with pytest.raises(
        UnsafeDoseError,
        match="Daily volume",
    ):
        service.set_for_pump(
            create_schedule(
                daily_volume_ml=101.0,
            )
        )

    persisted = repository.get_by_pump_id(1)

    assert persisted is not None
    assert persisted.id == original.id
    assert persisted.daily_volume_ml == 10.0


def test_delete_for_pump_deletes_schedule() -> None:
    service, repository = create_service()

    service.set_for_pump(
        create_schedule()
    )

    service.delete_for_pump(1)

    assert repository.get_by_pump_id(1) is None


def test_delete_for_pump_raises_when_schedule_does_not_exist() -> None:
    service, _ = create_service()

    with pytest.raises(
        ScheduleNotFoundError,
        match="Could not find schedule for pump 1",
    ):
        service.delete_for_pump(1)
