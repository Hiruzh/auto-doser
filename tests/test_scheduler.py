import asyncio
from datetime import datetime, time, timedelta, timezone

import pytest

from auto_doser.application.dosing import DoseRequest
from auto_doser.application.scheduler import Scheduler
from auto_doser.domain.schedule import DoseSchedule


class FakeScheduleRepository:
    def __init__(self, schedules: list[DoseSchedule]) -> None:
        self._schedules = schedules

    def get_active(self) -> list[DoseSchedule]:
        return [
            schedule
            for schedule in self._schedules
            if schedule.is_active
        ]


class FakeExecutionCoordinator:
    def __init__(self) -> None:
        self.requests: list[DoseRequest] = []
        self.request_received = asyncio.Event()

    async def submit_dose(self, request: DoseRequest) -> None:
        self.requests.append(request)
        self.request_received.set()


class FakeDateTimeClock:
    def __init__(self, current_time: datetime) -> None:
        self._current_time = current_time

    def now(self) -> datetime:
        return self._current_time


def make_schedule(
    *,
    pump_id: int = 1,
    daily_volume_ml: float = 12.0,
    doses_per_day: int = 4,
    start_time: time = time(12, 5),
    is_active: bool = True,
) -> DoseSchedule:
    return DoseSchedule(
        id=1,
        pump_id=pump_id,
        daily_volume_ml=daily_volume_ml,
        doses_per_day=doses_per_day,
        start_time=start_time,
        is_active=is_active,
    )


def test_calculates_first_dose_of_day() -> None:
    schedule = make_schedule()

    now = datetime(
        2026,
        8,
        23,
        10,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.pump_id == 1
    assert result.volume_ml == 3.0
    assert result.run_at == datetime(
        2026,
        8,
        23,
        12,
        5,
        tzinfo=timezone.utc,
    )


def test_calculates_next_dose_after_first_dose() -> None:
    schedule = make_schedule()

    now = datetime(
        2026,
        8,
        23,
        14,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.run_at == datetime(
        2026,
        8,
        23,
        18,
        5,
        tzinfo=timezone.utc,
    )


def test_calculates_next_dose_after_midnight() -> None:
    schedule = make_schedule()

    now = datetime(
        2026,
        8,
        23,
        23,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.run_at == datetime(
        2026,
        8,
        24,
        0,
        5,
        tzinfo=timezone.utc,
    )


def test_calculates_correct_dose_volume() -> None:
    schedule = make_schedule(
        daily_volume_ml=20.0,
        doses_per_day=8,
    )

    now = datetime(
        2026,
        8,
        23,
        10,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.volume_ml == 2.5


def test_one_dose_per_day_runs_at_start_time() -> None:
    schedule = make_schedule(
        daily_volume_ml=10.0,
        doses_per_day=1,
        start_time=time(8, 30),
    )

    now = datetime(
        2026,
        8,
        23,
        7,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.volume_ml == 10.0
    assert result.run_at == datetime(
        2026,
        8,
        23,
        8,
        30,
        tzinfo=timezone.utc,
    )


def test_one_dose_per_day_rolls_to_tomorrow() -> None:
    schedule = make_schedule(
        daily_volume_ml=10.0,
        doses_per_day=1,
        start_time=time(8, 30),
    )

    now = datetime(
        2026,
        8,
        23,
        9,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.run_at == datetime(
        2026,
        8,
        24,
        8,
        30,
        tzinfo=timezone.utc,
    )


def test_staggered_start_time_is_preserved() -> None:
    schedule = make_schedule(
        start_time=time(12, 5),
    )

    now = datetime(
        2026,
        8,
        23,
        18,
        0,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.run_at == datetime(
        2026,
        8,
        23,
        18,
        5,
        tzinfo=timezone.utc,
    )


def test_exact_schedule_time_runs_now() -> None:
    schedule = make_schedule()

    now = datetime(
        2026,
        8,
        23,
        12,
        5,
        tzinfo=timezone.utc,
    )

    result = Scheduler.calculate_next_dose(
        schedule=schedule,
        now=now,
    )

    assert result.run_at == now


@pytest.mark.asyncio
async def test_scheduler_submits_due_dose() -> None:
    now = datetime(
        2026,
        8,
        23,
        12,
        0,
        tzinfo=timezone.utc,
    )

    schedule = DoseSchedule(
        id=1,
        pump_id=2,
        daily_volume_ml=12.0,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )

    repository = FakeScheduleRepository([schedule])
    coordinator = FakeExecutionCoordinator()
    clock = FakeDateTimeClock(now)

    scheduler = Scheduler(
        scheduleRepository=repository,  # type: ignore[arg-type]
        executionCoordinator=coordinator,  # type: ignore[arg-type]
        clock=clock,  # type: ignore[arg-type]
    )

    scheduler_task = asyncio.create_task(
        scheduler.run()
    )

    try:
        await asyncio.wait_for(
            coordinator.request_received.wait(),
            timeout=1.0,
        )

        assert len(coordinator.requests) == 1

        request = coordinator.requests[0]

        assert request.pump_id == 2
        assert request.volume_ml == 3.0

    finally:
        scheduler_task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await scheduler_task


@pytest.mark.asyncio
async def test_scheduler_dispatches_earliest_schedule_first() -> None:
    now = datetime(
        2026,
        8,
        23,
        12,
        0,
        tzinfo=timezone.utc,
    )

    later_schedule = DoseSchedule(
        id=1,
        pump_id=1,
        daily_volume_ml=12.0,
        doses_per_day=4,
        start_time=time(12, 5),
        is_active=True,
    )

    due_schedule = DoseSchedule(
        id=2,
        pump_id=2,
        daily_volume_ml=20.0,
        doses_per_day=4,
        start_time=time(12, 0),
        is_active=True,
    )

    repository = FakeScheduleRepository(
        [later_schedule, due_schedule]
    )

    coordinator = FakeExecutionCoordinator()
    clock = FakeDateTimeClock(now)

    scheduler = Scheduler(
        scheduleRepository=repository,  # type: ignore[arg-type]
        executionCoordinator=coordinator,  # type: ignore[arg-type]
        clock=clock,  # type: ignore[arg-type]
    )

    scheduler_task = asyncio.create_task(
        scheduler.run()
    )

    try:
        await asyncio.wait_for(
            coordinator.request_received.wait(),
            timeout=1.0,
        )

        assert coordinator.requests[0].pump_id == 2
        assert coordinator.requests[0].volume_ml == 5.0

    finally:
        scheduler_task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await scheduler_task