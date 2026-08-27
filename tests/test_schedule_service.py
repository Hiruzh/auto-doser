import pytest

from auto_doser.application.safety import SafetyValidator
from auto_doser.application.schedule_service import ScheduleService
from auto_doser.domain.safety import SafetyLimits
from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import UnsafeDoseError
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


def test_create_valid_schedule_saves_schedule() -> None:
    repository = FakeScheduleRepository()
    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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
    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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
    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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

    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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

    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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

    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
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

    service = ScheduleService(
        repository=repository,
        safety_validator=create_safety_validator(),
    )

    assert service.get_all() == [saved_schedule]