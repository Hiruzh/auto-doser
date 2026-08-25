from datetime import time

import pytest

from auto_doser.domain.schedule import DoseSchedule
from auto_doser.exceptions import (
    ScheduleAlreadyExistsError,
    ScheduleNotFoundError,
)
from auto_doser.repositories.schedule.sqlite_schedule import SQLiteScheduleRepository


@pytest.fixture
def repository(tmp_path) -> SQLiteScheduleRepository:
    db_path = tmp_path / "test.db"
    return SQLiteScheduleRepository(str(db_path))


def test_save_and_get_schedule(
    repository: SQLiteScheduleRepository,
) -> None:
    schedule = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=12.0,
        doses_per_day=4,
        start_time=time(12, 5),
        is_active=True,
    )

    saved = repository.save(schedule)
    loaded = repository.get_by_id(saved.id)

    assert saved.id is not None
    assert loaded == saved


def test_get_all_returns_all_schedules(
    repository: SQLiteScheduleRepository,
) -> None:
    first = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=12.0,
            doses_per_day=4,
            start_time=time(12, 0),
            is_active=True,
        )
    )

    second = repository.save(
        DoseSchedule(
            id=None,
            pump_id=2,
            daily_volume_ml=6.0,
            doses_per_day=2,
            start_time=time(12, 5),
            is_active=False,
        )
    )

    schedules = repository.get_all()

    assert schedules == [first, second]


def test_get_active_returns_only_active_schedules(
    repository: SQLiteScheduleRepository,
) -> None:
    active = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=12.0,
            doses_per_day=4,
            start_time=time(12, 0),
            is_active=True,
        )
    )

    repository.save(
        DoseSchedule(
            id=None,
            pump_id=2,
            daily_volume_ml=6.0,
            doses_per_day=2,
            start_time=time(12, 5),
            is_active=False,
        )
    )

    schedules = repository.get_active()

    assert schedules == [active]


def test_update_schedule(
    repository: SQLiteScheduleRepository,
) -> None:
    saved = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=12.0,
            doses_per_day=4,
            start_time=time(12, 0),
            is_active=True,
        )
    )

    updated = repository.update(
        DoseSchedule(
            id=saved.id,
            pump_id=1,
            daily_volume_ml=20.0,
            doses_per_day=8,
            start_time=time(12, 5),
            is_active=False,
        )
    )

    assert updated.id == saved.id
    assert updated.pump_id == 1
    assert updated.daily_volume_ml == 20.0
    assert updated.doses_per_day == 8
    assert updated.start_time == time(12, 5)
    assert updated.is_active is False


def test_delete_schedule(
    repository: SQLiteScheduleRepository,
) -> None:
    saved = repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=12.0,
            doses_per_day=4,
            start_time=time(12, 0),
            is_active=True,
        )
    )

    assert saved.id is not None

    repository.delete(saved.id)

    with pytest.raises(ScheduleNotFoundError):
        repository.get_by_id(saved.id)


def test_get_by_id_raises_when_schedule_does_not_exist(
    repository: SQLiteScheduleRepository,
) -> None:
    with pytest.raises(ScheduleNotFoundError):
        repository.get_by_id(999)


def test_update_raises_when_schedule_has_no_id(
    repository: SQLiteScheduleRepository,
) -> None:
    schedule = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=12.0,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )

    with pytest.raises(ValueError):
        repository.update(schedule)


def test_update_raises_when_schedule_does_not_exist(
    repository: SQLiteScheduleRepository,
) -> None:
    schedule = DoseSchedule(
        id=999,
        pump_id=1,
        daily_volume_ml=12.0,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )

    with pytest.raises(ScheduleNotFoundError):
        repository.update(schedule)


def test_delete_raises_when_schedule_does_not_exist(
    repository: SQLiteScheduleRepository,
) -> None:
    with pytest.raises(ScheduleNotFoundError):
        repository.delete(999)


def test_cannot_save_two_schedules_for_same_pump(
    repository: SQLiteScheduleRepository,
) -> None:
    repository.save(
        DoseSchedule(
            id=None,
            pump_id=1,
            daily_volume_ml=12.0,
            doses_per_day=4,
            start_time=time(12, 0),
            is_active=True,
        )
    )

    duplicate = DoseSchedule(
        id=None,
        pump_id=1,
        daily_volume_ml=20.0,
        doses_per_day=8,
        start_time=time(12, 5),
        is_active=True,
    )

    with pytest.raises(ScheduleAlreadyExistsError):
        repository.save(duplicate)